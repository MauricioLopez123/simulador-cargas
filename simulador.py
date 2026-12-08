"""
Simulador de cargas eléctricas puntuales: fuerzas y campo eléctrico
====================================================================
Mecánica y Electromagnetismo - Proyecto final (tercer parcial)
ESCOM-IPN, grupo 2CV2
Autor: Mauricio López Juárez

El programa permite:
  * Definir un sistema de cargas puntuales en 1D (eje x) o 2D (plano xy).
  * Calcular, con la ley de Coulomb, la fuerza que cada carga ejerce sobre
    una carga elegida y la fuerza neta (principio de superposición).
  * Calcular el campo eléctrico total en varios puntos del espacio.
  * Graficar las cargas, las fuerzas y las líneas de campo.

Uso:
    python simulador.py                    -> menú interactivo
    python simulador.py --ejemplo 2        -> corre el caso de prueba 2
    python simulador.py --ejemplo 3 --guardar  -> además guarda las gráficas en PNG
"""

import argparse
import math
import os

import numpy as np
import matplotlib.pyplot as plt

from fisica import (K, UNIDADES_CARGA, UNIDADES_LONGITUD, MAX_CARGAS, TOLERANCIA,
                    Carga, Sistema, fuerzas_sobre, campo_en, sci, angulo,
                    sentido_1d, caso_ejemplo)
from graficas import graficar_fuerzas, graficar_campo

# ----------------------------------------------------------------------------
# Lectura de datos con validación
# ----------------------------------------------------------------------------
def leer_numero(mensaje, permitir_cero=True):
    """Pide un número real; repite hasta que el dato sea válido."""
    while True:
        texto = input(mensaje).strip().replace(",", ".")
        try:
            valor = float(texto)
        except ValueError:
            print("   ✗ Dato inválido: escribe un número (ej. 2.5, -3, 1e-6).")
            continue
        if not math.isfinite(valor):
            print("   ✗ El valor debe ser un número finito.")
            continue
        if not permitir_cero and valor == 0:
            print("   ✗ El valor no puede ser cero.")
            continue
        return valor


def leer_entero(mensaje, minimo, maximo):
    """Pide un entero dentro de [minimo, maximo]."""
    while True:
        texto = input(mensaje).strip()
        try:
            valor = int(texto)
        except ValueError:
            print(f"   ✗ Escribe un número entero entre {minimo} y {maximo}.")
            continue
        if minimo <= valor <= maximo:
            return valor
        print(f"   ✗ Debe estar entre {minimo} y {maximo}.")


def leer_opcion(mensaje, opciones):
    """Pide una opción que esté en la lista/diccionario `opciones`."""
    while True:
        texto = input(mensaje).strip()
        if texto in opciones:
            return texto
        print(f"   ✗ Opción no válida. Elige una de: {', '.join(opciones)}")


def posicion_ocupada(pos, cargas):
    """Regresa la carga que ya está en `pos` (o None)."""
    for c in cargas:
        if np.linalg.norm(c.pos - pos) < TOLERANCIA:
            return c
    return None


def leer_posicion(sistema, etiqueta):
    """Lee x (1D) o x, y (2D) y la regresa en metros."""
    f = sistema.u_long[1]
    u = sistema.u_long[0]
    x = leer_numero(f"   Posición x de {etiqueta} ({u}): ") * f
    y = 0.0
    if sistema.dim == 2:
        y = leer_numero(f"   Posición y de {etiqueta} ({u}): ") * f
    return np.array([x, y])


def capturar_sistema():
    """Menú de captura: dimensión, unidades y cargas."""
    print("\n¿En qué dimensión quieres trabajar?")
    print("  1) Una dimensión (cargas sobre el eje x)")
    print("  2) Dos dimensiones (cargas en el plano xy)")
    dim = int(leer_opcion("Opción: ", ["1", "2"]))

    print("\nUnidad de las cargas:  1) C   2) mC   3) μC   4) nC")
    u_carga = UNIDADES_CARGA[leer_opcion("Opción: ", UNIDADES_CARGA)]
    print("Unidad de las posiciones:  1) m   2) cm   3) mm")
    u_long = UNIDADES_LONGITUD[leer_opcion("Opción: ", UNIDADES_LONGITUD)]

    sistema = Sistema(dim, u_carga, u_long)
    minimo = 2 if dim == 1 else 3
    n = leer_entero(f"\n¿Cuántas cargas? (mínimo {minimo}, máximo {MAX_CARGAS}): ",
                    minimo, MAX_CARGAS)

    for i in range(1, n + 1):
        nombre = f"q{i}"
        print(f"\n-- Carga {nombre} --")
        q = leer_numero(f"   Valor de {nombre} con signo ({u_carga[0]}): ",
                        permitir_cero=False) * u_carga[1]
        while True:
            pos = leer_posicion(sistema, nombre)
            otra = posicion_ocupada(pos, sistema.cargas)
            if otra is None:
                break
            print(f"   ✗ Ya hay una carga ({otra.nombre}) en esa posición. "
                  "Dos cargas no pueden ocupar el mismo lugar.")
        sistema.cargas.append(Carga(nombre, q, pos[0], pos[1]))
    return sistema


def elegir_carga_objetivo(sistema):
    print("\n¿Sobre qué carga quieres calcular la fuerza?")
    for i, c in enumerate(sistema.cargas, start=1):
        print(f"  {i}) {c.nombre} = {sistema.q_usuario(c.q):+g} {sistema.u_carga[0]}")
    return leer_entero("Opción: ", 1, len(sistema.cargas)) - 1


def capturar_puntos(sistema):
    """Puntos donde se calculará el campo (no pueden coincidir con una carga)."""
    n = leer_entero("\n¿En cuántos puntos quieres calcular el campo eléctrico? "
                    "(mínimo 3, máximo 10): ", 3, 10)
    puntos = []
    for i in range(1, n + 1):
        print(f"\n-- Punto P{i} --")
        while True:
            p = leer_posicion(sistema, f"P{i}")
            c = posicion_ocupada(p, sistema.cargas)
            if c is None:
                break
            print(f"   ✗ P{i} coincide con la carga {c.nombre}: ahí el campo no está "
                  "definido (r = 0). Elige otro punto.")
        puntos.append(p)
    return puntos

def mostrar_sistema(sistema):
    uq, ul = sistema.u_carga[0], sistema.u_long[0]
    print("\n" + "=" * 70)
    print(f" SISTEMA DE CARGAS ({sistema.dim}D)   k = {K:.2e} N·m²/C²")
    print("=" * 70)
    for c in sistema.cargas:
        pos = f"x = {sistema.l_usuario(c.pos[0]):g} {ul}"
        if sistema.dim == 2:
            pos = f"({sistema.l_usuario(c.pos[0]):g}, {sistema.l_usuario(c.pos[1]):g}) {ul}"
        print(f"  {c.nombre}: {sistema.q_usuario(c.q):+g} {uq} = {c.q:+.3e} C   en {pos}")


def mostrar_fuerzas(sistema, idx, resultados, F_neta):
    obj = sistema.cargas[idx]
    print("\n" + "-" * 70)
    print(f" FUERZAS SOBRE {obj.nombre} ({sistema.q_usuario(obj.q):+g} {sistema.u_carga[0]})")
    print("-" * 70)
    for res in resultados:
        f = res["fuente"]
        nombre = f"F({f.nombre}→{obj.nombre})"
        print(f"\n  {nombre}: {res['tipo']}")
        print(f"     distancia r = {res['r']:.4f} m")
        print(f"     |F| = k|{obj.nombre}·{f.nombre}|/r² = {res['mag']:.4e} N")
        if sistema.dim == 1:
            print(f"     F = {sci(res['F'][0])} N   sentido: {sentido_1d(res['F'][0])}")
        else:
            print(f"     Fx = {sci(res['F'][0])} N   Fy = {sci(res['F'][1])} N   "
                  f"θ = {angulo(res['F']):.2f}°")

    mag = np.linalg.norm(F_neta)
    print("\n  >>> FUERZA NETA (suma vectorial)")
    if sistema.dim == 1:
        print(f"     F_neta = {sci(F_neta[0])} N")
        print(f"     |F_neta| = {mag:.4e} N   sentido: {sentido_1d(F_neta[0])}")
    else:
        print(f"     Fx = {sci(F_neta[0])} N   Fy = {sci(F_neta[1])} N")
        print(f"     |F_neta| = √(Fx² + Fy²) = {mag:.4e} N")
        print(f"     dirección θ = {angulo(F_neta):.2f}° (medido desde +x, antihorario)")

    # Verificación de F = qE: el campo de las OTRAS cargas en la posición del objetivo
    otras = [c for k_, c in enumerate(sistema.cargas) if k_ != idx]
    E_obj, _ = campo_en(obj.pos, otras)
    qE = obj.q * E_obj
    print("\n  Comprobación F = qE (E creado por las demás cargas en la posición de "
          f"{obj.nombre}):")
    print(f"     E = ({sci(E_obj[0])}, {sci(E_obj[1])}) N/C")
    print(f"     q·E = ({sci(qE[0])}, {sci(qE[1])}) N  ✓ coincide con F_neta")


def mostrar_campos(sistema, puntos, campos):
    ul = sistema.u_long[0]
    print("\n" + "-" * 70)
    print(" CAMPO ELÉCTRICO TOTAL EN LOS PUNTOS")
    print("-" * 70)
    for i, (p, (E, contrib)) in enumerate(zip(puntos, campos), start=1):
        if sistema.dim == 1:
            print(f"\n  P{i}: x = {sistema.l_usuario(p[0]):g} {ul}")
        else:
            print(f"\n  P{i}: ({sistema.l_usuario(p[0]):g}, {sistema.l_usuario(p[1]):g}) {ul}")
        for c, Ei, r in contrib:
            if sistema.dim == 1:
                print(f"     E por {c.nombre}: r = {r:.4f} m   E = {sci(Ei[0])} N/C")
            else:
                print(f"     E por {c.nombre}: r = {r:.4f} m   "
                      f"Ex = {sci(Ei[0])}  Ey = {sci(Ei[1])} N/C")
        mag = np.linalg.norm(E)
        if sistema.dim == 1:
            print(f"     >>> E total = {sci(E[0])} N/C   |E| = {mag:.4e} N/C   "
                  f"sentido: {sentido_1d(E[0])}")
        else:
            print(f"     >>> E total: Ex = {sci(E[0])} N/C   Ey = {sci(E[1])} N/C")
            print(f"         |E| = {mag:.4e} N/C   θ = {angulo(E):.2f}°")

# ----------------------------------------------------------------------------
# Programa principal
# ----------------------------------------------------------------------------
def ejecutar(sistema, idx, puntos, guardar=False, prefijo="resultado", graficas=True):
    mostrar_sistema(sistema)
    resultados, F_neta = fuerzas_sobre(sistema, idx)
    mostrar_fuerzas(sistema, idx, resultados, F_neta)
    campos = [campo_en(p, sistema.cargas) for p in puntos]
    mostrar_campos(sistema, puntos, campos)

    if not graficas:
        return
    ruta_f = ruta_c = None
    if guardar:
        os.makedirs("figuras", exist_ok=True)
        ruta_f = os.path.join("figuras", f"{prefijo}_fuerzas.png")
        ruta_c = os.path.join("figuras", f"{prefijo}_campo.png")
    print()
    graficar_fuerzas(sistema, idx, resultados, F_neta, ruta_f)
    graficar_campo(sistema, puntos, campos, ruta_c)
    print("\n(Cierra las ventanas de las gráficas para continuar)")
    plt.show()
    plt.close("all")


def menu():
    print("=" * 70)
    print("   SIMULADOR DE CARGAS ELÉCTRICAS PUNTUALES")
    print("   Ley de Coulomb · Superposición · Campo eléctrico")
    print("=" * 70)
    while True:
        print("\nMENÚ PRINCIPAL")
        print("  1) Capturar un sistema de cargas nuevo")
        print("  2) Cargar un caso de prueba del reporte")
        print("  0) Salir")
        op = leer_opcion("Opción: ", ["1", "2", "0"])
        if op == "0":
            print("¡Hasta luego!")
            return
        if op == "1":
            sistema = capturar_sistema()
            mostrar_sistema(sistema)
            idx = elegir_carga_objetivo(sistema)
            puntos = capturar_puntos(sistema)
            prefijo = "personalizado"
        else:
            print("  1) Caso 1 - una dimensión\n  2) Caso 2 - dos dimensiones\n"
                  "  3) Caso 3 - campo eléctrico (dipolo + carga)")
            n = int(leer_opcion("Opción: ", ["1", "2", "3"]))
            sistema, idx, puntos = caso_ejemplo(n)
            prefijo = f"caso{n}"
        guardar = leer_opcion("\n¿Guardar las gráficas como PNG en la carpeta "
                              "'figuras'? (s/n): ", ["s", "n", "S", "N"]).lower() == "s"
        ejecutar(sistema, idx, puntos, guardar, prefijo)


def main():
    parser = argparse.ArgumentParser(description="Simulador de cargas eléctricas puntuales")
    parser.add_argument("--ejemplo", type=int, choices=[1, 2, 3],
                        help="Ejecuta directamente un caso de prueba (1, 2 o 3)")
    parser.add_argument("--guardar", action="store_true",
                        help="Guarda las gráficas en la carpeta 'figuras'")
    parser.add_argument("--sin-graficas", action="store_true",
                        help="Solo muestra los resultados numéricos")
    args = parser.parse_args()

    if args.ejemplo:
        sistema, idx, puntos = caso_ejemplo(args.ejemplo)
        ejecutar(sistema, idx, puntos, args.guardar, f"caso{args.ejemplo}",
                 graficas=not args.sin_graficas)
    else:
        menu()


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma terminado.")
