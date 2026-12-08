"""
graficas_web.py - Gráficas interactivas (Plotly) para la aplicación web.

Permiten hacer zoom (rueda del mouse o recuadro), desplazarse y ver los
valores al pasar el mouse. Las líneas de campo se trazan integrando la
dirección de E a partir de puntos semilla alrededor de cada carga.
"""

import numpy as np
import plotly.graph_objects as go

from fisica import K, angulo, sentido_1d

COLOR_POS = "#d62728"
COLOR_NEG = "#1f77b4"
COLOR_PUNTO = "#ff7f0e"
COLORES_FUERZAS = ["#ff7f0e", "#2ca02c", "#9467bd", "#8c564b",
                   "#e377c2", "#17becf", "#bcbd22", "#7f7f7f"]

CONFIG = {
    "scrollZoom": True,
    "displaylogo": False,
    "toImageButtonOptions": {"format": "png", "scale": 2, "filename": "grafica"},
    "modeBarButtonsToRemove": ["select2d", "lasso2d"],
}


# ----------------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------------
def _rango(sistema, puntos=(), solo_cargas=False):
    """Rango de ejes (unidades del usuario). Si solo_cargas, ignora los puntos."""
    pts = [c.pos for c in sistema.cargas]
    if not solo_cargas:
        pts += list(puntos)
    xs = np.array([sistema.l_usuario(p[0]) for p in pts])
    ys = np.array([sistema.l_usuario(p[1]) for p in pts])
    span = max(xs.max() - xs.min(), ys.max() - ys.min(), 1e-12)
    m = 0.35 * span
    xr = [xs.min() - m, xs.max() + m]
    if sistema.dim == 1:
        yr = [-0.45 * span, 0.45 * span]
    else:
        yr = [ys.min() - m, ys.max() + m]
    return xr, yr, span


def _layout(fig, titulo, ul, xr, yr, dim, alto=620):
    fig.update_layout(
        title=dict(text=titulo, x=0.5, xanchor="center", font=dict(size=16)),
        height=alto, template="plotly_white", hovermode="closest",
        margin=dict(l=60, r=20, t=70, b=120),
        legend=dict(title="Simbología:", orientation="h", x=0, y=-0.12,
                    xanchor="left", yanchor="top", bgcolor="rgba(255,255,255,0.9)"),
        dragmode="pan",
    )
    fig.update_xaxes(title=f"x ({ul})", range=xr, zeroline=True, zerolinecolor="#999",
                     showgrid=True, gridcolor="#eee")
    fig.update_yaxes(title=f"y ({ul})" if dim == 2 else "", range=yr,
                     scaleanchor="x", scaleratio=1, zeroline=True,
                     zerolinecolor="#999", showgrid=True, gridcolor="#eee",
                     showticklabels=(dim == 2))


def _cargas(fig, sistema, idx_resaltada=None):
    """Dibuja las cargas (rojo +, azul −) con su valor al pasar el mouse."""
    uq = sistema.u_carga[0]
    for signo, color, nombre in [(1, COLOR_POS, "Carga positiva (+)"),
                                 (-1, COLOR_NEG, "Carga negativa (−)")]:
        sel = [(i, c) for i, c in enumerate(sistema.cargas) if np.sign(c.q) == signo]
        if not sel:
            continue
        fig.add_trace(go.Scatter(
            x=[sistema.l_usuario(c.pos[0]) for _, c in sel],
            y=[sistema.l_usuario(c.pos[1]) for _, c in sel],
            mode="markers+text",
            marker=dict(size=[30 if i == idx_resaltada else 24 for i, _ in sel],
                        color=color, opacity=1,
                        line=dict(width=[4 if i == idx_resaltada else 2 for i, _ in sel],
                                  color=["gold" if i == idx_resaltada else "white"
                                         for i, _ in sel])),
            text=[f"<b>{c.nombre}</b>" for _, c in sel],
            textposition="top center", textfont=dict(size=13),
            customdata=[[f"{sistema.q_usuario(c.q):+g} {uq}", f"{c.q:+.3e}"] for _, c in sel],
            hovertemplate="<b>%{text}</b> = %{customdata[0]}<br>(%{customdata[1]} C)"
                          "<br>x = %{x:.4g}, y = %{y:.4g}<extra></extra>",
            name=nombre))
        # signo dentro del círculo
        fig.add_trace(go.Scatter(
            x=[sistema.l_usuario(c.pos[0]) for _, c in sel],
            y=[sistema.l_usuario(c.pos[1]) for _, c in sel],
            mode="text", text=["+" if signo > 0 else "−"] * len(sel),
            textfont=dict(size=17, color="white"), hoverinfo="skip", showlegend=False))


def _flecha(fig, x0, y0, x1, y1, color, ancho):
    fig.add_annotation(x=x1, y=y1, ax=x0, ay=y0, xref="x", yref="y", axref="x", ayref="y",
                       showarrow=True, arrowhead=3, arrowsize=1.1, arrowwidth=ancho,
                       arrowcolor=color, text="")


# ----------------------------------------------------------------------------
# Gráfica de fuerzas
# ----------------------------------------------------------------------------
def fig_fuerzas(sistema, idx, resultados, F_neta):
    obj = sistema.cargas[idx]
    xr, yr, span = _rango(sistema)
    ul = sistema.u_long[0]
    fig = go.Figure()

    mags = [r["mag"] for r in resultados] + [np.linalg.norm(F_neta)]
    escala = 0.30 * span / max(mags)
    ox, oy = sistema.l_usuario(obj.pos[0]), sistema.l_usuario(obj.pos[1])
    paso = 0.07 * span if sistema.dim == 1 else 0.0

    vectores = [(r["F"], COLORES_FUERZAS[k % len(COLORES_FUERZAS)], 3,
                 f"F({r['fuente'].nombre}→{obj.nombre}) = {r['mag']:.3e} N ({r['tipo']})")
                for k, r in enumerate(resultados)]
    txt_neta = (f"F neta = {np.linalg.norm(F_neta):.3e} N, "
                + (sentido_1d(F_neta[0]) if sistema.dim == 1 else f"θ = {angulo(F_neta):.1f}°"))
    vectores.append((F_neta, "black", 5, txt_neta))

    for k, (F, color, ancho, etiqueta) in enumerate(vectores):
        y0 = oy - paso * (k + 1) if sistema.dim == 1 else oy
        if sistema.dim == 1:
            fig.add_trace(go.Scatter(x=[ox, ox], y=[oy, y0], mode="lines",
                                     line=dict(color="gray", dash="dot", width=1),
                                     hoverinfo="skip", showlegend=False))
        x1, y1 = ox + F[0] * escala, y0 + F[1] * escala
        _flecha(fig, ox, y0, x1, y1, color, ancho)
        # traza invisible para leyenda y para mostrar valores con el mouse
        fig.add_trace(go.Scatter(
            x=[ox, x1], y=[y0, y1], mode="lines", line=dict(color=color, width=ancho),
            opacity=0, name=etiqueta, showlegend=False,
            hovertemplate=f"{etiqueta}<br>Fx = {F[0]:.4e} N<br>Fy = {F[1]:.4e} N<extra></extra>"))
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines",
                                 line=dict(color=color, width=ancho), name=etiqueta))

    _cargas(fig, sistema, idx)
    _layout(fig, f"Fuerzas sobre {obj.nombre} — sistema en {sistema.dim}D "
                 "<br><sup>longitud de cada flecha proporcional a |F|</sup>",
            ul, xr, yr, sistema.dim, alto=460 if sistema.dim == 1 else 680)
    return fig


# ----------------------------------------------------------------------------
# Líneas de campo
# ----------------------------------------------------------------------------
def _campo_puntos(P, cargas):
    """Campo en un arreglo de puntos P (n, 2), en metros."""
    E = np.zeros_like(P)
    for c in cargas:
        d = P - c.pos
        r3 = np.linalg.norm(d, axis=1) ** 3
        r3[r3 == 0] = np.inf
        E += K * c.q * d / r3[:, None]
    return E


def _trazar_lineas(cargas, limites_m, span_m, densidad):
    """Integra las líneas de campo (RK2 con paso fijo) a partir de semillas
    alrededor de cada carga. Regresa una lista de arreglos (n, 2) en metros."""
    qmax = max(abs(c.q) for c in cargas)
    r0 = 0.02 * span_m
    ds = 0.006 * span_m
    (xmin, xmax), (ymin, ymax) = limites_m
    w, h = xmax - xmin, ymax - ymin
    caja = (xmin - w, xmax + w, ymin - h, ymax + h)
    hay_pos = any(c.q > 0 for c in cargas)

    lineas = []
    for sentido in (1, -1):          # +1: desde cargas +, -1: hacia atrás desde cargas −
        semillas, origen = [], []
        for c in cargas:
            if np.sign(c.q) != sentido:
                continue
            n = max(6, int(round(densidad * abs(c.q) / qmax)))
            ang = np.linspace(0, 2 * np.pi, n, endpoint=False) + 0.1
            for a in ang:
                semillas.append(c.pos + r0 * np.array([np.cos(a), np.sin(a)]))
                origen.append(cargas.index(c))
        if not semillas:
            continue
        P = np.array(semillas)
        org = np.array(origen)                      # índice de la carga de origen
        posiciones = np.array([c.pos for c in cargas])
        activos = np.ones(len(P), bool)
        trazos = [[p.copy()] for p in P]
        for _ in range(1500):
            if not activos.any():
                break
            idxs = np.where(activos)[0]
            Q = P[idxs]
            E1 = _campo_puntos(Q, cargas)
            u1 = sentido * E1 / np.linalg.norm(E1, axis=1)[:, None]
            E2 = _campo_puntos(Q + 0.5 * ds * u1, cargas)
            u2 = sentido * E2 / np.linalg.norm(E2, axis=1)[:, None]
            Q = Q + ds * u2
            P[idxs] = Q
            for k, i in enumerate(idxs):
                trazos[i].append(Q[k].copy())
            # Se detiene si sale de la zona o llega a otra carga
            fuera = ~((caja[0] < Q[:, 0]) & (Q[:, 0] < caja[1]) &
                      (caja[2] < Q[:, 1]) & (Q[:, 1] < caja[3]))
            dist = np.linalg.norm(Q[:, None, :] - posiciones[None, :, :], axis=2)
            dist[np.arange(len(idxs)), org[idxs]] = np.inf
            cerca = (dist < 0.9 * r0).any(axis=1)
            activos[idxs[fuera | cerca]] = False
        for i, t in enumerate(trazos):
            t = np.array(t)
            # Las líneas de una carga − que terminan en una carga + ya se trazaron
            if sentido == -1 and hay_pos:
                fin = t[-1]
                if any(c.q > 0 and np.linalg.norm(fin - c.pos) < r0 for c in cargas):
                    continue
            lineas.append(t)
    return lineas


def conviene_enfocar(sistema, puntos):
    """True si algún punto está tan lejos que las cargas se verían diminutas."""
    _, _, s_all = _rango(sistema, puntos)
    _, _, s_q = _rango(sistema, solo_cargas=True)
    return s_all > 3 * s_q


def fig_campo(sistema, puntos, campos, densidad=16, enfocar_cargas=False):
    ul = sistema.u_long[0]
    f = sistema.u_long[1]
    xr, yr, span = _rango(sistema, puntos, solo_cargas=enfocar_cargas)
    xr_all, yr_all, span_all = _rango(sistema, puntos)
    fig = go.Figure()

    # Mapa de intensidad (cubre todo, aunque la vista inicial esté enfocada)
    # Malla NO uniforme: fina cerca de las cargas y gruesa lejos de ellas.
    # Cubre una zona más grande que la vista para que al alejarse (zoom out)
    # no queden huecos.
    xq, yq, span_q = _rango(sistema, solo_cargas=True)
    cx, cy = np.mean(xr_all), np.mean(yr_all)
    lado = 1.6 * max(xr_all[1] - xr_all[0], yr_all[1] - yr_all[0])
    cqx, cqy = np.mean(xq), np.mean(yq)
    lado_q = 1.2 * span_q
    xs = np.unique(np.concatenate([np.linspace(cx - lado, cx + lado, 160),
                                   np.linspace(cqx - lado_q, cqx + lado_q, 260)]))
    ys = np.unique(np.concatenate([np.linspace(cy - lado, cy + lado, 160),
                                   np.linspace(cqy - lado_q, cqy + lado_q, 260)]))
    X, Y = np.meshgrid(xs, ys)
    P = np.column_stack([X.ravel() * f, Y.ravel() * f])
    E = _campo_puntos(P, sistema.cargas)
    Emag = np.linalg.norm(E, axis=1).reshape(X.shape)
    logE = np.log10(np.where(Emag > 0, Emag, np.nan))
    # Junto a cada carga E → ∞; se recorta la escala para que no domine el color
    finitos = logE[np.isfinite(logE)]
    logE = np.clip(logE, None, np.percentile(finitos, 99.0))
    fig.add_trace(go.Heatmap(
        x=xs, y=ys, z=logE, customdata=Emag, colorscale="Viridis", opacity=0.55,
        zsmooth=False, name="Intensidad",
        colorbar=dict(title=dict(text="log₁₀|E|<br>(N/C)"), thickness=14, len=0.8,
                      x=1.01),
        hovertemplate="x = %{x:.4g}, y = %{y:.4g}<br>|E| = %{customdata:.3e} N/C"
                      "<extra>Mapa de intensidad</extra>"))

    # Líneas de campo
    lim_m = ((xr_all[0] * f, xr_all[1] * f), (yr_all[0] * f, yr_all[1] * f))
    lineas = _trazar_lineas(sistema.cargas, lim_m, span_q * f, densidad)
    lx, ly, ax_, ay_, ang = [], [], [], [], []
    for t in lineas:
        tu = t / f
        lx += list(tu[:, 0]) + [None]
        ly += list(tu[:, 1]) + [None]
        # puntas de flecha sobre la línea (dentro de la vista)
        for frac in (0.18, 0.5):
            k = int(frac * (len(tu) - 1))
            if k + 1 < len(tu):
                d = tu[k + 1] - tu[k]
                ax_.append(tu[k, 0]); ay_.append(tu[k, 1])
                ang.append(90 - np.degrees(np.arctan2(d[1], d[0])))
    fig.add_trace(go.Scatter(x=lx, y=ly, mode="lines", line=dict(color="#24324a", width=1.2),
                             hoverinfo="skip", name="Líneas de campo"))
    fig.add_trace(go.Scatter(x=ax_, y=ay_, mode="markers",
                             marker=dict(symbol="arrow", size=9, angle=ang, color="#24324a"),
                             hoverinfo="skip", showlegend=False))

    _cargas(fig, sistema)

    # Puntos del usuario con la dirección de E
    L = 0.12 * span
    for i, (p, (Ep, _)) in enumerate(zip(puntos, campos), start=1):
        px, py = sistema.l_usuario(p[0]), sistema.l_usuario(p[1])
        mag = np.linalg.norm(Ep)
        u = Ep / mag
        _flecha(fig, px, py, px + u[0] * L, py + u[1] * L, COLOR_PUNTO, 4)
        dir_txt = sentido_1d(Ep[0]) if sistema.dim == 1 else f"θ = {angulo(Ep):.2f}°"
        fig.add_trace(go.Scatter(
            x=[px], y=[py], mode="markers+text", text=[f"<b>P{i}</b>"],
            textposition="bottom center",
            marker=dict(symbol="square", size=12, color=COLOR_PUNTO,
                        line=dict(color="black", width=1)),
            name=f"P{i}: |E| = {mag:.3e} N/C",
            hovertemplate=f"<b>P{i}</b> ({px:g}, {py:g}) {ul}<br>"
                          f"Ex = {Ep[0]:.4e} N/C<br>Ey = {Ep[1]:.4e} N/C<br>"
                          f"|E| = {mag:.4e} N/C<br>{dir_txt}<extra></extra>"))

    _layout(fig, f"Líneas de campo eléctrico — sistema en {sistema.dim}D"
                 "<br><sup>salen de las cargas + y entran a las −; "
                 "el color indica la intensidad</sup>",
            ul, xr, yr, sistema.dim, alto=460 if sistema.dim == 1 else 740)
    return fig
