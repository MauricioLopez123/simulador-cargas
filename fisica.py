"""
fisica.py - Modelo físico del simulador
Ley de Coulomb, principio de superposición y campo eléctrico.
"""

import math

import numpy as np

# ----------------------------------------------------------------------------
# Constantes y unidades
# ----------------------------------------------------------------------------
K = 8.99e9  # Constante de Coulomb (N·m²/C²)

UNIDADES_CARGA = {          # opción: (símbolo, factor para pasar a coulombs)
    "1": ("C", 1.0),
    "2": ("mC", 1e-3),
    "3": ("μC", 1e-6),
    "4": ("nC", 1e-9),
}
UNIDADES_LONGITUD = {       # opción: (símbolo, factor para pasar a metros)
    "1": ("m", 1.0),
    "2": ("cm", 1e-2),
    "3": ("mm", 1e-3),
}

MAX_CARGAS = 10
TOLERANCIA = 1e-9  # m. Dos posiciones más cercanas que esto se consideran iguales

# ----------------------------------------------------------------------------
# Estructuras de datos
# ----------------------------------------------------------------------------
class Carga:
    """Carga puntual: valor en coulombs y posición (x, y) en metros."""

    def __init__(self, nombre, q, x, y=0.0):
        self.nombre = nombre
        self.q = q                       # C (con signo)
        self.pos = np.array([x, y])      # m


class Sistema:
    """Conjunto de cargas + dimensión + unidades elegidas por el usuario."""

    def __init__(self, dim, u_carga, u_long):
        self.dim = dim                   # 1 o 2
        self.u_carga = u_carga           # (símbolo, factor)
        self.u_long = u_long             # (símbolo, factor)
        self.cargas = []

    # Conversiones para mostrar datos en las unidades del usuario
    def q_usuario(self, q):
        return q / self.u_carga[1]

    def l_usuario(self, l):
        return l / self.u_long[1]

# ----------------------------------------------------------------------------
# Física: ley de Coulomb y superposición
# ----------------------------------------------------------------------------
def fuerza_entre(objetivo, fuente):
    """
    Fuerza que la carga `fuente` ejerce sobre la carga `objetivo`.

        F = k |q1 q2| / r²     (magnitud)
        F_vec = k q1 q2 / r² · û,   û = vector unitario de la fuente al objetivo

    Si q1·q2 > 0 (mismo signo) la fuerza apunta en +û  -> repulsión.
    Si q1·q2 < 0 (signo contrario) apunta en -û       -> atracción.
    """
    d = objetivo.pos - fuente.pos           # vector de la fuente al objetivo
    r = np.linalg.norm(d)
    u = d / r
    magnitud = K * abs(objetivo.q * fuente.q) / r**2
    F = K * objetivo.q * fuente.q / r**2 * u
    tipo = "repulsiva" if objetivo.q * fuente.q > 0 else "atractiva"
    return F, r, magnitud, tipo


def fuerzas_sobre(sistema, idx):
    """Fuerzas individuales sobre la carga idx y fuerza neta (superposición)."""
    objetivo = sistema.cargas[idx]
    resultados = []
    F_neta = np.zeros(2)
    for j, fuente in enumerate(sistema.cargas):
        if j == idx:
            continue  # una carga no ejerce fuerza sobre sí misma
        F, r, mag, tipo = fuerza_entre(objetivo, fuente)
        resultados.append({"fuente": fuente, "F": F, "r": r, "mag": mag, "tipo": tipo})
        F_neta += F
    return resultados, F_neta


def campo_en(punto, cargas):
    """
    Campo eléctrico total en `punto` (superposición):
        E_vec = Σ k q_i / r_i² · û_i,   û_i va de la carga i hacia el punto.
    Regresa el campo total y la contribución de cada carga.
    """
    E_total = np.zeros(2)
    contribuciones = []
    for c in cargas:
        d = punto - c.pos
        r = np.linalg.norm(d)
        E = K * c.q / r**2 * (d / r)
        contribuciones.append((c, E, r))
        E_total += E
    return E_total, contribuciones


def campo_en_malla(X, Y, cargas):
    """Campo en una malla (para dibujar líneas de campo). X, Y en metros."""
    Ex = np.zeros_like(X)
    Ey = np.zeros_like(Y)
    for c in cargas:
        dx = X - c.pos[0]
        dy = Y - c.pos[1]
        r3 = np.hypot(dx, dy) ** 3
        r3[r3 == 0] = np.inf
        Ex += K * c.q * dx / r3
        Ey += K * c.q * dy / r3
    return Ex, Ey

# ----------------------------------------------------------------------------
# Formato de resultados
# ----------------------------------------------------------------------------
def sci(v):
    if abs(v) < 1e-20:   # evita mostrar "-0.0000e+00"
        v = 0.0
    return f"{v: .4e}"


def angulo(v):
    """Dirección del vector medida desde +x, en grados [0, 360)."""
    return math.degrees(math.atan2(v[1], v[0])) % 360


def sentido_1d(vx):
    if abs(vx) < 1e-30:
        return "nulo"
    return "+x (→ hacia la derecha)" if vx > 0 else "−x (← hacia la izquierda)"


# ----------------------------------------------------------------------------
# Casos de prueba precargados (los del reporte)
# ----------------------------------------------------------------------------
def caso_ejemplo(n):
    """Regresa (sistema, índice de la carga objetivo, puntos de campo)."""
    uq, ul = UNIDADES_CARGA["3"], UNIDADES_LONGITUD["1"]   # μC y m
    if n == 1:
        s = Sistema(1, uq, ul)
        s.cargas = [Carga("q1", +3e-6, 0.0), Carga("q2", -5e-6, 0.2),
                    Carga("q3", +2e-6, 0.5)]
        idx = 1  # fuerza sobre q2
        puntos = [np.array([-0.1, 0.0]), np.array([0.1, 0.0]), np.array([0.35, 0.0])]
    elif n == 2:
        s = Sistema(2, uq, ul)
        s.cargas = [Carga("q1", +2e-6, 0.0, 0.0), Carga("q2", -3e-6, 0.3, 0.0),
                    Carga("q3", +4e-6, 0.0, 0.4)]
        idx = 0  # fuerza sobre q1
        puntos = [np.array([0.3, 0.4]), np.array([0.15, 0.0]), np.array([-0.2, -0.2])]
    else:
        s = Sistema(2, uq, ul)
        s.cargas = [Carga("q1", +5e-6, -0.2, 0.0), Carga("q2", -5e-6, 0.2, 0.0),
                    Carga("q3", +2e-6, 0.0, 0.3)]
        idx = 2  # fuerza sobre q3
        puntos = [np.array([0.0, 0.0]), np.array([0.0, -0.2]), np.array([0.3, 0.3])]
    return s, idx, puntos

