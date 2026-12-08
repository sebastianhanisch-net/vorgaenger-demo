"""Plotly-Abbildungen (alle Achsen gesperrt, `fixedrange`). Gitter tragen zusätzlich ein Zeichen in der Zelle (● lebendig), nie nur Farbe."""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import vrg_constants as C
import vrg_enum as E
import vrg_evaluation as ev


def _fest(fig, hoehe=340, legende=True):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    fig.update_layout(height=hoehe, margin=dict(l=50, r=20, t=50, b=50), showlegend=legende, legend=dict(orientation="h", y=-0.25))
    return fig


def grid_figure(z, titel: str) -> go.Figure:
    """Zustand als Gitter: lebende Zellen dunkel und mit ●, tote hell; Zeilen von oben nach unten, quadratische Zellen."""
    z = np.asarray(z)
    n = z.shape[0]
    text = [["●" if v else "" for v in zeile] for zeile in z]
    fig = go.Figure(go.Heatmap(z=z, text=text, texttemplate="%{text}", textfont=dict(color="white", size=max(8, 22 - n)), showscale=False, xgap=1, ygap=1,
                               colorscale=[[0, C.COLOR_DEAD], [1, C.COLOR_ALIVE]], zmin=0, zmax=1, hoverinfo="skip"))
    fig.update_layout(title=dict(text=titel, font=dict(size=14)), height=300, margin=dict(l=10, r=10, t=40, b=10))
    fig.update_xaxes(visible=False, fixedrange=True, constrain="domain")
    fig.update_yaxes(visible=False, fixedrange=True, autorange="reversed", scaleanchor="x")
    return fig


def exakt_figure(p_prozent: int) -> go.Figure:
    """Exakter Anteil ohne Vorgänger gegen p für n = 3, 4, 5 (Aufzählung); senkrechte Linie bei dem gewählten p."""
    ps = np.round(np.arange(0, 101) / 100.0, 2)
    fig = go.Figure()
    for farbe, n in zip(C.COLOR_LINE, C.N_TABELLE):
        z = ev.tabellen()["exakt"][str(n)]
        fig.add_trace(go.Scatter(x=ps, y=[100 * E.anteil_ohne_vorgaenger(z["E"], z["N"], float(p)) for p in ps], mode="lines", name=f"{n}×{n} (exakt)", line=dict(color=farbe)))
    fig.add_vline(x=p_prozent / 100.0, line=dict(dash="dot", color="gray"), annotation_text=f"p = {ev.de(p_prozent / 100, 2)}", annotation_position="top")
    fig.update_xaxes(title="Dichte p des Zielzustands", range=[0, 1])
    fig.update_yaxes(title="ohne Vorgänger in %", range=[0, 100])
    return _fest(fig)


def aufwand_figure() -> go.Figure:
    t = ev.tabellen()["aufwand"]
    fig = go.Figure(go.Scatter(x=[z["n"] for z in t], y=[z["konf_med_alle"] for z in t], mode="lines+markers", line=dict(color=C.COLOR_LINE[0]), name="Median der Konflikte (p = 0,5)"))
    fig.update_xaxes(title="Seitenlänge n des Torus", dtick=1)
    fig.update_yaxes(title="Konflikte, Median (log)", type="log")
    return _fest(fig, legende=False)


def dichte_figure() -> go.Figure:
    """Links: Anteil ohne Vorgänger (n = 4, 5 exakt als Linie; n = 6 bis 8 gemessen mit Standardfehler). Rechts: Median der Konflikte je Ausgang."""
    t = ev.tabellen()
    fig = make_subplots(rows=1, cols=2, subplot_titles=("Anteil ohne Vorgänger", "Median der Konflikte (CP-SAT, Tabelle)"), horizontal_spacing=0.12)
    ps = np.round(np.arange(5, 96, 1) / 100.0, 2)
    for farbe, n in zip(C.COLOR_LINE[:2], (4, 5)):
        z = t["exakt"][str(n)]
        fig.add_trace(go.Scatter(x=ps, y=[100 * E.anteil_ohne_vorgaenger(z["E"], z["N"], float(p)) for p in ps], mode="lines", name=f"{n}×{n} exakt", line=dict(color=farbe)), row=1, col=1)
    for k, n in enumerate((6, 7, 8)):
        farbe = C.COLOR_LINE[2 + k]
        zs = sorted((z for z in t["pgrid"] if z["n"] == n), key=lambda z: z["p"])
        fig.add_trace(go.Scatter(x=[z["p"] for z in zs], y=[100 * z["anteil_ohne"] for z in zs], mode="markers+lines", name=f"{n}×{n} gemessen",
                                 error_y=dict(type="data", array=[100 * z["se"] for z in zs], visible=True), line=dict(color=farbe, dash="dot")), row=1, col=1)
        for art, symbol, feld in (("mit Vorgänger", "circle", "konf_med_mit"), ("ohne Vorgänger", "square", "konf_med_ohne")):
            pts = [(z["p"], z[feld]) for z in zs if z[feld] is not None and (z["gefunden"] if feld.endswith("mit") else z["ohne"]) >= 10]
            fig.add_trace(go.Scatter(x=[a for a, b in pts], y=[b for a, b in pts], mode="markers+lines", name=f"{n}×{n}, {art}", line=dict(color=farbe, dash="solid" if symbol == "square" else "dot"),
                                     marker=dict(symbol=symbol), showlegend=False), row=1, col=2)
    fig.update_xaxes(title_text="Dichte p des Zielzustands", range=[0, 1], row=1, col=1)
    fig.update_xaxes(title_text="Dichte p des Zielzustands", range=[0.15, 0.65], row=1, col=2)
    fig.update_yaxes(title_text="in %", range=[0, 100], row=1, col=1)
    fig.update_yaxes(title_text="Konflikte (log)", type="log", row=1, col=2)
    return _fest(fig, hoehe=380)


def planted_figure() -> go.Figure:
    t = [e for e in ev.tabellen()["planted"] if "zufall" in e]
    namen = [f"n = {e['n']}, q = {ev.de(e['q'], 1)}" for e in t]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=namen, y=[e["bild"]["konf_med_alle"] for e in t], name="Bild eines Zufallszustands (lösbar)", marker_color=C.COLOR_GEFUNDEN))
    fig.add_trace(go.Bar(x=namen, y=[e["zufall"]["konf_med_alle"] for e in t], name="Zufallszustand ähnlicher Dichte", marker_color=C.COLOR_LINE[1]))
    fig.update_yaxes(title="Konflikte, Median (log)", type="log")
    fig.update_layout(barmode="group")
    return _fest(fig)


def gross_figure() -> go.Figure:
    t = ev.tabellen()["gross"]
    namen = [f"n = {z['n']}, p = {ev.de(z['p'], 1)}" for z in t]
    fig = go.Figure()
    for feld, name, farbe in (("gefunden", "gefunden", C.COLOR_GEFUNDEN), ("ohne", "kein Vorgänger (bewiesen)", C.COLOR_OHNE), ("unbekannt", "unbekannt nach 30 s", C.COLOR_UNBEKANNT)):
        fig.add_trace(go.Bar(x=namen, y=[z[feld] for z in t], name=name, marker_color=farbe))
    fig.update_layout(barmode="stack")
    fig.update_yaxes(title="Zahl der Zustände")
    return _fest(fig)


def kodierung_figure() -> go.Figure:
    t = ev.tabellen()["kodierung"]
    fig = make_subplots(rows=1, cols=2, subplot_titles=("Konflikte bzw. Knoten, Median", "Sekunden, Median"), horizontal_spacing=0.15)
    namen = [f"n = {z['n']}" for z in t]
    for a, farbe in zip(("tabelle", "onehot", "highs"), C.COLOR_LINE):
        label = C.AUFBAU_LABELS[a]
        fig.add_trace(go.Bar(x=namen, y=[z[a]["konf_med"] for z in t], name=label, marker_color=farbe), row=1, col=1)
        fig.add_trace(go.Bar(x=namen, y=[z[a]["sek_med"] for z in t], name=label, marker_color=farbe, showlegend=False), row=1, col=2)
    fig.update_yaxes(type="log", row=1, col=1)
    fig.update_yaxes(type="log", row=1, col=2)
    fig.update_layout(barmode="group")
    return _fest(fig)
