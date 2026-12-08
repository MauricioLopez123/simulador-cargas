"""
graficas.py - Visualizaciones del simulador (Matplotlib)
Cargas, fuerzas individuales, fuerza neta y líneas de campo.
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from fisica import campo_en_malla, angulo, sentido_1d

COLOR_POSITIVA = "#d62728"   # rojo
COLOR_NEGATIVA = "#1f77b4"   # azul
COLOR_NETA = "black"
COLORES_FUERZAS = ["#ff7f0e", "#2ca02c", "#9467bd", "#8c564b",
                   "#e377c2", "#17becf", "#bcbd22", "#7f7f7f"]


# ----------------------------------------------------------------------------
# Gráficas
# ----------------------------------------------------------------------------
def limites(sistema, puntos=()):
    """Rango de los ejes (en unidades del usuario) que encierra cargas y puntos."""
    pts = [c.pos for c in sistema.cargas] + list(puntos)
    xs = [sistema.l_usuario(p[0]) for p in pts]
    ys = [sistema.l_usuario(p[1]) for p in pts]
    span = max(max(xs) - min(xs), max(ys) - min(ys))
    margen = 0.35 * span
    xlim = (min(xs) - margen, max(xs) + margen)
    if sistema.dim == 1:
        ylim = (-0.45 * span, 0.45 * span)
    else:
        ylim = (min(ys) - margen, max(ys) + margen)
    return xlim, ylim, span


def dibujar_cargas(ax, sistema, idx_resaltada=None):
    uq = sistema.u_carga[0]
    for i, c in enumerate(sistema.cargas):
        x, y = sistema.l_usuario(c.pos[0]), sistema.l_usuario(c.pos[1])
        color = COLOR_POSITIVA if c.q > 0 else COLOR_NEGATIVA
        borde = "gold" if i == idx_resaltada else "white"
        ax.scatter(x, y, s=520, color=color, edgecolors=borde, linewidths=3, zorder=5)
        ax.text(x, y, "+" if c.q > 0 else "−", color="white", fontsize=16,
                fontweight="bold", ha="center", va="center", zorder=6)
        ax.annotate(f"{c.nombre} = {sistema.q_usuario(c.q):+g} {uq}", (x, y),
                    xytext=(0, 20), textcoords="offset points", ha="center",
                    fontsize=10, fontweight="bold", zorder=7,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=color, alpha=0.9))


def leyenda_cargas():
    return [
        Line2D([], [], marker="o", ls="", ms=12, color=COLOR_POSITIVA, label="Carga positiva (+)"),
        Line2D([], [], marker="o", ls="", ms=12, color=COLOR_NEGATIVA, label="Carga negativa (−)"),
    ]


def flecha(ax, inicio, vec, color, lw, zorder=4):
    ax.annotate("", xy=(inicio[0] + vec[0], inicio[1] + vec[1]), xytext=inicio,
                arrowprops=dict(arrowstyle="-|>", color=color, lw=lw,
                                mutation_scale=20, shrinkA=0, shrinkB=0),
                zorder=zorder)


def graficar_fuerzas(sistema, idx, resultados, F_neta, guardar=None):
    obj = sistema.cargas[idx]
    xlim, ylim, span = limites(sistema)
    ul = sistema.u_long[0]

    fig, ax = plt.subplots(figsize=(10, 7.5))
    if sistema.dim == 1:
        ax.axhline(0, color="gray", lw=1)
    dibujar_cargas(ax, sistema, idx)

    # Flechas con longitud proporcional a la magnitud (la mayor = 30% del rango)
    mags = [r["mag"] for r in resultados] + [np.linalg.norm(F_neta)]
    escala = 0.30 * span / max(mags)
    origen = (sistema.l_usuario(obj.pos[0]), sistema.l_usuario(obj.pos[1]))
    handles = leyenda_cargas()

    # En 1D todas las flechas quedan sobre el eje x; para que no se encimen
    # se dibujan un poco debajo del eje, una por renglón.
    paso = 0.07 * span if sistema.dim == 1 else 0.0

    def inicio(k_):
        if sistema.dim == 1:
            y0 = origen[1] - paso * (k_ + 1)
            ax.plot([origen[0], origen[0]], [origen[1], y0], ls=":", color="gray", lw=1)
            return (origen[0], y0)
        return origen

    for k_, res in enumerate(resultados):
        color = COLORES_FUERZAS[k_ % len(COLORES_FUERZAS)]
        v = res["F"] * escala
        flecha(ax, inicio(k_), v, color, 2.2)
        etiqueta = (f"F({res['fuente'].nombre}→{obj.nombre}) = {res['mag']:.3e} N "
                    f"({res['tipo']})")
        handles.append(Line2D([], [], color=color, lw=2.2, label=etiqueta))

    v = F_neta * escala
    flecha(ax, inicio(len(resultados)), v, COLOR_NETA, 3.8, zorder=5)
    if sistema.dim == 1:
        txt = f"F neta = {np.linalg.norm(F_neta):.3e} N, {sentido_1d(F_neta[0])}"
    else:
        txt = f"F neta = {np.linalg.norm(F_neta):.3e} N, θ = {angulo(F_neta):.1f}°"
    handles.append(Line2D([], [], color=COLOR_NETA, lw=3.8, label=txt))

    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)
    ax.set_xlabel(f"x ({ul})")
    ax.set_ylabel(f"y ({ul})")
    if sistema.dim == 1:
        ax.set_yticks([])
        ax.set_ylabel("")
    ax.set_title(f"Fuerzas sobre {obj.nombre} — sistema en {sistema.dim}D\n"
                 "(longitud de cada flecha proporcional a |F|)", fontsize=12)
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1),
              fontsize=9, title="Simbología")
    fig.tight_layout()
    if guardar:
        fig.savefig(guardar, dpi=150, bbox_inches="tight")
        print(f"  Gráfica guardada en: {guardar}")
    return fig


def graficar_campo(sistema, puntos, campos, guardar=None):
    xlim, ylim, span = limites(sistema, puntos)
    ul = sistema.u_long[0]
    f = sistema.u_long[1]

    # Malla para las líneas de campo (en metros para el cálculo)
    xs = np.linspace(xlim[0], xlim[1], 300)
    ys = np.linspace(ylim[0], ylim[1], 300)
    Xu, Yu = np.meshgrid(xs, ys)
    Ex, Ey = campo_en_malla(Xu * f, Yu * f, sistema.cargas)
    E = np.hypot(Ex, Ey)

    # Se ocultan los alrededores de cada carga (ahí E → ∞)
    mascara = np.zeros_like(E, dtype=bool)
    for c in sistema.cargas:
        cx, cy = sistema.l_usuario(c.pos[0]), sistema.l_usuario(c.pos[1])
        mascara |= np.hypot(Xu - cx, Yu - cy) < 0.03 * span
    Ex = np.ma.masked_array(Ex, mascara)
    Ey = np.ma.masked_array(Ey, mascara)
    logE = np.ma.masked_array(np.log10(E + 1e-300), mascara)

    fig, ax = plt.subplots(figsize=(10, 7.5))
    strm = ax.streamplot(xs, ys, Ex, Ey, color=logE, cmap="viridis",
                         density=1.6, linewidth=1, arrowsize=1.2)
    cbar = fig.colorbar(strm.lines, ax=ax, shrink=0.8 if sistema.dim == 2 else 0.45)
    cbar.set_label("log₁₀ |E|  (E en N/C)")
    dibujar_cargas(ax, sistema)

    # Vectores de campo en los puntos del usuario (misma longitud, indican dirección)
    L = 0.12 * span
    handles = leyenda_cargas()
    for i, (p, (Ep, _)) in enumerate(zip(puntos, campos), start=1):
        px, py = sistema.l_usuario(p[0]), sistema.l_usuario(p[1])
        mag = np.linalg.norm(Ep)
        u = Ep / mag if mag > 0 else np.zeros(2)
        flecha(ax, (px, py), u * L, "#ff7f0e", 3, zorder=8)
        ax.scatter(px, py, marker="s", s=60, color="#ff7f0e", edgecolors="black", zorder=9)
        ax.annotate(f"P{i}", (px, py), xytext=(-8, -16), textcoords="offset points",
                    fontsize=10, fontweight="bold", zorder=9,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="#ff7f0e"))
        handles.append(Line2D([], [], marker="s", color="#ff7f0e", lw=0,
                              label=f"P{i}: |E| = {mag:.3e} N/C"))
    handles.append(Line2D([], [], color="#ff7f0e", lw=3,
                          label="Dirección de E en el punto"))

    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.set_xlabel(f"x ({ul})")
    ax.set_ylabel(f"y ({ul})")
    ax.set_title(f"Líneas de campo eléctrico — sistema en {sistema.dim}D\n"
                 "(las líneas salen de las cargas + y entran a las −)", fontsize=12)
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.22, 1),
              fontsize=9, title="Simbología")
    fig.tight_layout()
    if guardar:
        fig.savefig(guardar, dpi=150, bbox_inches="tight")
        print(f"  Gráfica guardada en: {guardar}")
    return fig

