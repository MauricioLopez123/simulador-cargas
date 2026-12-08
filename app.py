"""
app.py - Interfaz web del simulador de cargas eléctricas (Streamlit)
Mecánica y Electromagnetismo - Proyecto final (tercer parcial)
ESCOM-IPN, grupo 3CM2 - Mauricio López Juárez

Ejecutar:  streamlit run app.py
"""

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import streamlit as st

from fisica import (K, UNIDADES_CARGA, UNIDADES_LONGITUD, MAX_CARGAS, TOLERANCIA,
                    Carga, Sistema, fuerzas_sobre, campo_en, angulo, sentido_1d,
                    caso_ejemplo)
from graficas import graficar_fuerzas, graficar_campo
from graficas_web import fig_fuerzas, fig_campo, conviene_enfocar, CONFIG

st.set_page_config(page_title="Simulador de cargas eléctricas", page_icon="⚡",
                   layout="wide")

SIMB_CARGA = {v[0]: v for v in UNIDADES_CARGA.values()}      # "μC" -> ("μC", 1e-6)
SIMB_LONG = {v[0]: v for v in UNIDADES_LONGITUD.values()}     # "m"  -> ("m", 1.0)


# ----------------------------------------------------------------------------
# Estado inicial
# ----------------------------------------------------------------------------
def df_cargas(filas):
    return pd.DataFrame(filas, columns=["q", "x", "y"]).astype(float)


def df_puntos(filas):
    return pd.DataFrame(filas, columns=["x", "y"]).astype(float)


def cargar_caso(n):
    """Pone en la interfaz los datos de un caso de prueba del reporte."""
    s, idx, puntos = caso_ejemplo(n)
    st.session_state.dim = "1D (eje x)" if s.dim == 1 else "2D (plano xy)"
    st.session_state.u_carga = s.u_carga[0]
    st.session_state.u_long = s.u_long[0]
    st.session_state.cargas = df_cargas(
        [[s.q_usuario(c.q), s.l_usuario(c.pos[0]), s.l_usuario(c.pos[1])] for c in s.cargas])
    st.session_state.puntos = df_puntos(
        [[s.l_usuario(p[0]), s.l_usuario(p[1])] for p in puntos])
    st.session_state.objetivo = f"q{idx + 1}"
    st.session_state.version += 1   # obliga a redibujar las tablas editables


def cambio_dimension():
    """Al cambiar entre 1D y 2D se cargan datos válidos para esa dimensión
    (si solo se ocultara la columna y, varias cargas podrían quedar encimadas)."""
    if st.session_state.dim.startswith("1D"):
        cargar_caso(1)
        st.session_state.aviso = "Modo 1D: se cargó el Caso 1 como ejemplo. Edita la tabla libremente."
    else:
        cargar_caso(2)
        st.session_state.aviso = "Modo 2D: se cargó el Caso 2 como ejemplo. Edita la tabla libremente."


if "version" not in st.session_state:
    st.session_state.version = 0
    cargar_caso(2)


# ----------------------------------------------------------------------------
# Barra lateral: configuración
# ----------------------------------------------------------------------------
with st.sidebar:
    st.title("⚡ Configuración")
    st.radio("Dimensión del sistema", ["1D (eje x)", "2D (plano xy)"], key="dim",
             on_change=cambio_dimension)
    c1, c2 = st.columns(2)
    c1.selectbox("Unidad de carga", list(SIMB_CARGA), key="u_carga")
    c2.selectbox("Unidad de longitud", list(SIMB_LONG), key="u_long")

    st.divider()
    st.subheader("📊 Gráficas")
    st.radio("Tipo de gráfica", ["Interactiva (con zoom)", "Estática (imagen)"],
             key="tipo_graf",
             help="Interactiva: zoom con la rueda del mouse, arrastrar para moverse y "
                  "valores al pasar el mouse. Estática: imagen fija (Matplotlib).")

    st.divider()
    st.subheader("📂 Casos de prueba del reporte")
    st.caption("Cargan datos de ejemplo. Después puedes editarlos.")
    st.button("Caso 1 · Una dimensión", width="stretch", on_click=cargar_caso, args=(1,))
    st.button("Caso 2 · Dos dimensiones", width="stretch", on_click=cargar_caso, args=(2,))
    st.button("Caso 3 · Campo eléctrico", width="stretch", on_click=cargar_caso, args=(3,))

    st.divider()
    st.caption(f"k = {K:.2e} N·m²/C²\n\nMecánica y Electromagnetismo · ESCOM-IPN · 3CM2\n\n"
               "Mauricio López Juárez")

if st.session_state.get("aviso"):
    st.toast(st.session_state.pop("aviso"), icon="ℹ️")

dim = 1 if st.session_state.dim.startswith("1D") else 2
uq = SIMB_CARGA[st.session_state.u_carga]
ul = SIMB_LONG[st.session_state.u_long]
v = st.session_state.version

st.title("Simulador de cargas eléctricas puntuales")
st.markdown("Ley de Coulomb · principio de superposición · campo eléctrico. "
            "Edita las tablas y los resultados se recalculan al instante.")

# ----------------------------------------------------------------------------
# Entrada de datos
# ----------------------------------------------------------------------------
col_q, col_p = st.columns([3, 2])
with col_q:
    st.subheader("1️⃣ Cargas")
    st.caption(f"Valor con signo en **{uq[0]}**, posiciones en **{ul[0]}**. "
               f"Mínimo {2 if dim == 1 else 3} cargas, máximo {MAX_CARGAS}. "
               "Usa la última fila para agregar y el ícono de la izquierda para borrar.")
    cargas_df = st.data_editor(
        st.session_state.cargas, key=f"ed_cargas_{v}", num_rows="dynamic",
        width="stretch",
        column_order=["q", "x"] if dim == 1 else ["q", "x", "y"],
        column_config={
            "q": st.column_config.NumberColumn(f"Carga ({uq[0]})", format="%.4g"),
            "x": st.column_config.NumberColumn(f"x ({ul[0]})", format="%.4g"),
            "y": st.column_config.NumberColumn(f"y ({ul[0]})", format="%.4g"),
        })
with col_p:
    st.subheader("2️⃣ Puntos para el campo")
    st.caption(f"Posiciones en **{ul[0]}**. Mínimo 3 puntos.")
    puntos_df = st.data_editor(
        st.session_state.puntos, key=f"ed_puntos_{v}", num_rows="dynamic",
        width="stretch",
        column_order=["x"] if dim == 1 else ["x", "y"],
        column_config={
            "x": st.column_config.NumberColumn(f"x ({ul[0]})", format="%.4g"),
            "y": st.column_config.NumberColumn(f"y ({ul[0]})", format="%.4g"),
        })


# ----------------------------------------------------------------------------
# Validación y construcción del sistema
# ----------------------------------------------------------------------------
def construir():
    """Valida las tablas. Regresa (sistema, puntos, errores)."""
    errores = []
    s = Sistema(dim, uq, ul)
    filas = cargas_df.reset_index(drop=True)
    minimo = 2 if dim == 1 else 3
    if len(filas) < minimo:
        errores.append(f"En {dim}D se necesitan al menos {minimo} cargas (hay {len(filas)}).")
    if len(filas) > MAX_CARGAS:
        errores.append(f"El máximo es {MAX_CARGAS} cargas.")
    for i, f in filas.iterrows():
        nombre = f"q{i + 1}"
        cols = ["q", "x"] if dim == 1 else ["q", "x", "y"]
        valores = [f.get(c) for c in cols]
        if any(pd.isna(val) or not np.isfinite(val) for val in valores):
            errores.append(f"{nombre}: todos los datos deben ser numéricos (hay una celda vacía).")
            continue
        if f["q"] == 0:
            errores.append(f"{nombre}: la carga no puede valer cero.")
            continue
        y = 0.0 if dim == 1 else f["y"] * ul[1]
        nueva = Carga(nombre, f["q"] * uq[1], f["x"] * ul[1], y)
        for c in s.cargas:
            if np.linalg.norm(c.pos - nueva.pos) < TOLERANCIA:
                errores.append(f"{nombre} está en la misma posición que {c.nombre}: "
                               "dos cargas no pueden ocupar el mismo lugar.")
        s.cargas.append(nueva)

    puntos = []
    pts = puntos_df.reset_index(drop=True)
    if len(pts) < 3:
        errores.append(f"Se necesitan al menos 3 puntos para el campo (hay {len(pts)}).")
    for i, f in pts.iterrows():
        cols = ["x"] if dim == 1 else ["x", "y"]
        if any(pd.isna(f.get(c)) or not np.isfinite(f.get(c)) for c in cols):
            errores.append(f"P{i + 1}: las coordenadas deben ser numéricas.")
            continue
        p = np.array([f["x"] * ul[1], 0.0 if dim == 1 else f["y"] * ul[1]])
        for c in s.cargas:
            if np.linalg.norm(c.pos - p) < TOLERANCIA:
                errores.append(f"P{i + 1} coincide con {c.nombre}: ahí el campo no está "
                               "definido (r = 0).")
        puntos.append(p)
    return s, puntos, errores


sistema, puntos, errores = construir()
if errores:
    st.error("**Revisa los datos:**\n\n" + "\n".join(f"- {e}" for e in errores))
    st.stop()



# ----------------------------------------------------------------------------
# Utilidades de formato
# ----------------------------------------------------------------------------
def e(v, unidad=""):
    """Notación científica legible: 5.993 × 10⁻¹ N"""
    if abs(v) < 1e-20:
        return f"0 {unidad}".strip()
    m, ex = f"{v:.4e}".split("e")
    if int(ex) == 0:
        return f"{m} {unidad}".strip()
    sup = str(int(ex)).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))
    return f"{m} × 10{sup} {unidad}".strip()


def tex(v, dec=4):
    """Número en notación científica para LaTeX: 2.000 \\times 10^{-6}"""
    if abs(v) < 1e-20:
        return "0"
    m, ex = f"{v:.{dec}e}".split("e")
    ex = int(ex)
    return m if ex == 0 else rf"{m}\times10^{{{ex}}}"


def direccion(vec):
    return sentido_1d(vec[0]) if dim == 1 else f"θ = {angulo(vec):.2f}°"


def mostrar_figura(fig):
    st.pyplot(fig, width="stretch")
    plt.close(fig)


INTERACTIVA = st.session_state.get("tipo_graf", "Interactiva").startswith("Interactiva")
AYUDA_ZOOM = ("🖱️ **Rueda del mouse:** zoom · **Arrastrar:** moverse · "
              "**Doble clic:** volver a la vista original · **Pasar el mouse:** ver valores · "
              "📷 (arriba a la derecha de la gráfica): descargar como PNG")


# ----------------------------------------------------------------------------
# Resultados
# ----------------------------------------------------------------------------
st.divider()
tab_f, tab_e, tab_t, tab_u = st.tabs(["🎯 Fuerzas", "🧲 Campo eléctrico",
                                       "📘 Fundamento físico", "❓ Cómo usar"])

# --- Fuerzas -----------------------------------------------------------------
with tab_f:
    nombres = [c.nombre for c in sistema.cargas]
    if st.session_state.get("objetivo") not in nombres:
        st.session_state.objetivo = nombres[0]
    sel = st.selectbox("¿Sobre qué carga se calcula la fuerza?", nombres, key="objetivo",
                       format_func=lambda n: f"{n} = "
                       f"{sistema.q_usuario(sistema.cargas[nombres.index(n)].q):+g} {uq[0]}")
    idx = nombres.index(sel)
    obj = sistema.cargas[idx]
    resultados, F_neta = fuerzas_sobre(sistema, idx)
    mag = np.linalg.norm(F_neta)

    st.markdown(f"#### Fuerza neta sobre {obj.nombre}")
    m = st.columns(4 if dim == 2 else 2)
    if dim == 2:
        m[0].metric("Fx", e(F_neta[0], "N"))
        m[1].metric("Fy", e(F_neta[1], "N"))
        m[2].metric("|F neta|", e(mag, "N"))
        m[3].metric("Dirección (desde +x)", f"{angulo(F_neta):.2f}°")
    else:
        m[0].metric("|F neta|", e(mag, "N"))
        m[1].metric("Sentido", sentido_1d(F_neta[0]))

    izq = st.container()
    with izq:
        st.markdown("#### Fuerzas individuales")
        filas = []
        for r in resultados:
            fila = {"Fuerza": f"F({r['fuente'].nombre}→{obj.nombre})",
                    "Tipo": r["tipo"],
                    "r (m)": f"{r['r']:.4f}",
                    "|F| (N)": e(r["mag"])}
            if dim == 2:
                fila["Fx (N)"] = e(r["F"][0])
                fila["Fy (N)"] = e(r["F"][1])
                fila["θ"] = f"{angulo(r['F']):.2f}°"
            else:
                fila["Sentido"] = sentido_1d(r["F"][0])
            filas.append(fila)
        st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")

        with st.expander("🔍 Ver el cálculo paso a paso"):
            for r in resultados:
                f = r["fuente"]
                st.markdown(f"**F({f.nombre}→{obj.nombre})** · {r['tipo']}")
                st.latex(rf"|F| = k\frac{{|{obj.nombre}\,{f.nombre}|}}{{r^2}} = "
                         rf"(8.99\times10^{{9}})\frac{{|({tex(obj.q, 3)})({tex(f.q, 3)})|}}"
                         rf"{{({r['r']:.4f})^2}} = {tex(r['mag'])}\ \text{{N}}")
            if dim == 2:
                st.markdown("**Suma vectorial (superposición)**")
                st.latex(rf"F_x = \sum F_{{x,i}} = {tex(F_neta[0])}\ \text{{N}},\qquad "
                         rf"F_y = \sum F_{{y,i}} = {tex(F_neta[1])}\ \text{{N}}")
                st.latex(rf"|F| = \sqrt{{F_x^2+F_y^2}} = {tex(mag)}\ \text{{N}},\qquad "
                         rf"\theta = \tan^{{-1}}\!\left(\frac{{F_y}}{{F_x}}\right) = "
                         rf"{angulo(F_neta):.2f}^\circ")
            else:
                st.latex(rf"F_{{neta}} = \sum F_i = {tex(F_neta[0])}\ \text{{N}}")

        with st.expander("✅ Comprobación: F = qE"):
            otras = [c for k_, c in enumerate(sistema.cargas) if k_ != idx]
            E_obj, _ = campo_en(obj.pos, otras)
            qE = obj.q * E_obj
            st.markdown(f"Campo que crean las **demás** cargas en la posición de {obj.nombre}:")
            st.latex(rf"\vec E = ({tex(E_obj[0])},\ {tex(E_obj[1])})\ \text{{N/C}}")
            st.latex(rf"{obj.nombre}\,\vec E = ({tex(qE[0])},\ {tex(qE[1])})\ \text{{N}}")
            ok = np.allclose(qE, F_neta, rtol=1e-9, atol=1e-30)
            (st.success if ok else st.error)(
                "Coincide con la fuerza neta ✔" if ok else "No coincide")
    if INTERACTIVA:
        st.caption(AYUDA_ZOOM)
        st.plotly_chart(fig_fuerzas(sistema, idx, resultados, F_neta),
                        config=CONFIG, width="stretch", theme=None)
    else:
        with st.columns([1, 10, 1])[1]:
            mostrar_figura(graficar_fuerzas(sistema, idx, resultados, F_neta))

# --- Campo -------------------------------------------------------------------
with tab_e:
    campos = [campo_en(p, sistema.cargas) for p in puntos]
    izq = st.container()
    with izq:
        st.markdown("#### Campo eléctrico total en cada punto")
        filas = []
        for i, (p, (E, _)) in enumerate(zip(puntos, campos), start=1):
            fila = {"Punto": f"P{i}"}
            if dim == 2:
                fila["Posición"] = (f"({sistema.l_usuario(p[0]):g}, "
                                    f"{sistema.l_usuario(p[1]):g}) {ul[0]}")
                fila["Ex (N/C)"] = e(E[0])
                fila["Ey (N/C)"] = e(E[1])
                fila["|E| (N/C)"] = e(np.linalg.norm(E))
                fila["θ"] = f"{angulo(E):.2f}°"
            else:
                fila["Posición"] = f"x = {sistema.l_usuario(p[0]):g} {ul[0]}"
                fila["E (N/C)"] = e(E[0])
                fila["|E| (N/C)"] = e(np.linalg.norm(E))
                fila["Sentido"] = sentido_1d(E[0])
            filas.append(fila)
        st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")

        with st.expander("🔍 Contribución de cada carga (superposición)"):
            for i, (E, contrib) in enumerate(campos, start=1):
                st.markdown(f"**P{i}**")
                tabla = []
                for c, Ei, r in contrib:
                    fila = {"Carga": c.nombre, "r (m)": f"{r:.4f}",
                            "|E| (N/C)": e(np.linalg.norm(Ei))}
                    if dim == 2:
                        fila["Ex"] = e(Ei[0])
                        fila["Ey"] = e(Ei[1])
                    else:
                        fila["E"] = e(Ei[0])
                    tabla.append(fila)
                st.dataframe(pd.DataFrame(tabla), hide_index=True, width="stretch")
        st.info("Las líneas **salen** de las cargas positivas y **entran** a las negativas. "
                "El color indica la intensidad del campo (escala logarítmica). Las flechas "
                "naranjas muestran la dirección de E en cada punto. En la gráfica "
                "interactiva, pasa el mouse por cualquier lugar para ver |E| ahí.")
    if INTERACTIVA:
        c1, c2 = st.columns([2, 1])
        densidad = c1.slider("Densidad de líneas de campo", 8, 32, 16, step=2,
                             help="Número de líneas que salen de la carga más grande.")
        lejos = conviene_enfocar(sistema, puntos)
        enfocar = c2.checkbox("Enfocar la vista en las cargas", value=lejos,
                              help="Útil cuando un punto está muy lejos y las cargas se ven "
                                   "diminutas. Los puntos lejanos siguen ahí: aleja el zoom.")
        if enfocar and lejos:
            st.caption("🔎 Vista enfocada en las cargas: algún punto queda fuera; "
                       "aleja el zoom o desmarca la casilla para verlo.")
        st.caption(AYUDA_ZOOM)
        with st.spinner("Trazando líneas de campo..."):
            st.plotly_chart(fig_campo(sistema, puntos, campos, densidad, enfocar),
                            config=CONFIG, width="stretch", theme=None)
    else:
        with st.columns([1, 10, 1])[1]:
            mostrar_figura(graficar_campo(sistema, puntos, campos))

# --- Fundamento --------------------------------------------------------------
with tab_t:
    a, b = st.columns(2)
    with a:
        st.markdown("#### Ley de Coulomb")
        st.latex(r"F = k\frac{|q_1 q_2|}{r^2},\qquad k = 8.99\times10^{9}\ "
                 r"\mathrm{N\,m^2/C^2}")
        st.markdown("La fuerza entre dos cargas puntuales es proporcional al producto de "
                    "sus magnitudes e inversamente proporcional al cuadrado de la distancia. "
                    "Cargas del **mismo signo se repelen** y de **signo contrario se atraen**.")
        st.latex(r"\vec F_{j\to i} = k\frac{q_i q_j}{r^2}\,\hat u_{j\to i}")
        st.markdown("Si $q_iq_j>0$ la fuerza apunta en $+\\hat u$ (repulsión); si "
                    "$q_iq_j<0$ apunta en $-\\hat u$ (atracción).")
    with b:
        st.markdown("#### Principio de superposición")
        st.latex(r"\vec F_{neta} = \sum_{j\neq i}\vec F_{j\to i}")
        st.markdown("La fuerza neta es la **suma vectorial** de las fuerzas que ejerce cada "
                    "carga por separado (una carga no ejerce fuerza sobre sí misma).")
        st.markdown("#### Campo eléctrico")
        st.latex(r"E = k\frac{|q|}{r^2},\qquad \vec E = \sum_i k\frac{q_i}{r_i^2}\hat u_i,"
                 r"\qquad \vec F = q\vec E")
        st.markdown("El campo es la fuerza por unidad de carga que sentiría una carga de "
                    "prueba positiva. Apunta hacia afuera de las cargas + y hacia las −.")
    st.markdown("#### Limitaciones del modelo de cargas puntuales")
    st.markdown("- Supone que las cargas no tienen tamaño; los objetos reales tienen "
                "dimensiones y su carga está distribuida.\n"
                "- Cuando r → 0 la fuerza y el campo tienden a infinito, por eso no se "
                "calculan sobre la posición de una carga.\n"
                "- Es un modelo **electrostático**: las cargas están fijas, no se mueven ni "
                "se consideran efectos magnéticos.\n"
                "- Supone vacío (no hay un material dieléctrico entre las cargas).")

# --- Cómo usar ---------------------------------------------------------------
with tab_u:
    st.markdown("""
1. En la barra lateral elige **1D** o **2D** y las **unidades** (todo se convierte al SI
   internamente; los resultados salen en m, N y N/C).
2. Captura las **cargas** en la tabla: valor con signo y posición. Para agregar una carga
   escribe en la última fila; para borrar, selecciona la fila y usa el bote de basura.
3. Captura al menos **3 puntos** donde quieras conocer el campo.
4. En la pestaña **Fuerzas** elige la carga sobre la que se calcula la fuerza.
5. Revisa las tablas, las gráficas y el cálculo paso a paso.

**Validaciones:** solo se aceptan números, ninguna carga puede valer cero, dos cargas no
pueden estar en la misma posición, un punto de campo no puede coincidir con una carga, y
nunca se calcula la fuerza de una carga sobre sí misma.

También hay una versión de consola: `python simulador.py`.
""")
