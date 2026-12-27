"""Rückwärts: Gibt es einen Vorgänger? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Die Regel des Spiels des Lebens (B3/S23) rechnet vorwärts billig; hier die Gegenfrage auf dem n×n-Torus: hat ein Zustand y einen Vorgänger x mit F(x) = y?
Aufzählung (n <= 5) als Wahrheit, Löser (CP-SAT, HiGHS) für Zufallszustände bis n = 8 live, eingefrorene Messungen darüber.

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import math
import time

import streamlit as st

import vrg_constants as C
import vrg_enum as E
import vrg_evaluation as ev
import vrg_life as L
import vrg_loeser as S
import vrg_transfer as T
import vrg_visualization as V
from vrg_layout import dunkles_design, kopf_css
from vrg_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Rückwärts – Sebastian Hanisch", layout="wide")

AUSGANG_TEXT = {S.GEFUNDEN: "gefunden", S.KEIN_VORGAENGER: "kein Vorgänger (bewiesen)", S.UNBEKANNT: "unbekannt", S.FEHLT: "Löser fehlt"}


@st.cache_data(show_spinner=False)
def _suche(n, p, seed, aufbau, zeit, grenze):
    y = ev.ziel_zustand(n, p, seed)
    return S.suche_vorgaenger(y, aufbau, float(zeit), grenze or None)


@st.cache_data(show_spinner=False)
def _vorgaenger_zahl(n, p, seed):
    return T.vorgaenger_zahl(ev.ziel_zustand(n, p, seed))


@st.cache_data(show_spinner=False)
def _vorwaerts_us(n, p, seed):
    """Wanduhr eines Vorwärtsschritts in Mikrosekunden (Median von 200 Aufrufen)."""
    y = ev.ziel_zustand(n, p, seed)
    zeiten = []
    for _ in range(200):
        t0 = time.perf_counter()
        L.schritt(y)
        zeiten.append(time.perf_counter() - t0)
    zeiten.sort()
    return 1e6 * zeiten[len(zeiten) // 2]


@st.cache_data(show_spinner=False)
def _vorgaenger_3x3(code):
    return E.vorgaenger_aufzaehlen(E.feld_von(code, 3), 3)


def _zeile(res):
    aufwand = f"{ev.tausend(res.aufwand)} {res.einheit}" if res.aufwand is not None else "–"
    return f"{AUSGANG_TEXT[res.ausgang]} · {aufwand} · {ev.de(res.sekunden, 2)} s"


def _live_knopf(schluessel, beschriftung, parameter, rechne, zeige, hilfe=""):
    """Knopf für einen Löser-Lauf, der nicht bei jedem Rerun laufen soll; das Ergebnis bleibt, solange die Parameter gleich sind."""
    if st.button(beschriftung, key=f"knopf_{schluessel}", help=hilfe):
        with st.spinner("Der Löser rechnet (Zeitgrenze je Lösung: siehe Knopf-Hilfe, ein Faden) …"):
            st.session_state[f"live_{schluessel}"] = (parameter, rechne())
    r = st.session_state.get(f"live_{schluessel}")
    if r and r[0] == parameter:
        zeige(r[1])


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in vrg_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧩 Rückwärts: Gibt es einen Vorgänger?")
st.markdown(
    """
Die Regel des **Spiels des Lebens** (B3/S23, synchron, Rand umlaufend) rechnet **vorwärts** billig: aus einem Zustand folgt der nächste. Gefragt wird hier **rückwärts**:
Gibt es zu einem Zustand y einen **Vorgänger** x, aus dem y in einem Schritt entsteht? Zustände ohne Vorgänger heißen **Gärten Eden** (englisch Garden of Eden). Ein **Orphan** ist etwas anderes: ein endliches Muster ohne Vorgänger auf dem unendlichen Gitter; laut Kari (Skript, Abschnitt 2.4) gibt es keins mit 6×6-Quadrat.
Auf kleinen **Tori** (n×n-Gitter, Rand umlaufend) zählt die App alle Zustände aus (n ≤ 5), sucht für Zufallszustände mit einem **Löser** (CP-SAT, HiGHS) und misst,
wie der Anteil ohne Vorgänger von der Dichte p abhängt, was die Suche kostet und wo sie **unbekannt** endet. Erfundene Zufallszustände, ein Modell, keine Beratung.

Weiter unten: das **Ergebnis** der Suche für Ihre Einstellung, sechs Abschnitte **🔬 Experiment**, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert die Vorgängersuche", expanded=True):
    st.markdown(
        """
1. **Vorwärts:** jede Zelle zählt ihre acht Nachbarn (Rand umlaufend, **Torus**). Eine tote Zelle mit genau drei lebenden Nachbarn wird lebendig, eine lebende mit zwei oder drei bleibt lebendig, alle anderen sind danach tot.
2. **Rückwärts als Aufgabe:** gesucht ist ein Zustand x mit F(x) = y. Je Zelle gibt es eine Variable x und die Summe s der acht Nachbarn; das Paar (x, s) muss zum Zielwert y der Zelle passen (3 von 18 Paaren bei y = 1, die anderen 15 bei y = 0).
3. **Drei Ausgänge, nie vermischt:** **gefunden** (jedes x wird mit dem Vorwärtsschritt nachgeprüft), **kein Vorgänger** (Auskunft des Lösers: `INFEASIBLE`; bei 90 Zuständen von einem zweiten Löser bestätigt) und **unbekannt** (Zeit- oder Konfliktgrenze erreicht: keine Aussage).
4. **Warum es Gärten Eden gibt:** F ist nicht injektiv (das leere Brett und eine einzelne lebende Zelle haben dasselbe Bild). Bei den endlich vielen 2^(n²) Zuständen heißt das: nicht jeder Zustand ist ein Bild, es bleiben Zustände ohne Vorgänger.

| Verfahren in der App | Was es tut | Zähleinheit |
|---|---|---|
| **Aufzählung** (bitparallel) | prüft alle 2^(n²) Zustände, welche im Bild von F liegen (n ≤ 5) | Zustände |
| **Zeilen-Transfermatrix** | zählt die Vorgänger eines Zustands zeilenweise über ein Matrizenprodukt (n ≤ 4 live) | Vorgänger |
| **CP-SAT „Tabelle“** | Constraint-Programming-Löser mit Lernen aus Konflikten; (x, s) muss in einer Paartabelle liegen | **Konflikte**: Widersprüche, aus denen der Löser eine neue Regel lernt |
| **CP-SAT „onehot“** | derselbe Löser, aber neun Binärvariablen je Zelle (genau eine für s) mit Implikationen | Konflikte |
| **HiGHS** | gemischt-ganzzahliger Löser (Branch-and-Bound), onehot-Zeilen, nur Zulässigkeit | **Knoten** des Suchbaums |
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Zielzustand y**")
    n = st.slider("Seitenlänge n des Torus", *bounds("n_slider"), key="n_slider",
                  help=f"Der Torus hat n×n Zellen. Live gerechnet wird bis n = {C.N_LIVE_MAX}; für n = 9 und 10 zeigt die App die eingefrorene Messung.")
    p = st.slider("Dichte p des Zielzustands (%)", *bounds("p_slider"), step=round(100 * C.P_STEP), key="p_slider", format="%d %%",
                  help="Jede Zelle von y ist mit dieser Wahrscheinlichkeit lebendig (Zufallszustand). Nicht die Dichte eines Startzustands.")
    seed = st.number_input("Zufalls-Seed des Zustands", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neuen Zustand ziehen", width="stretch", on_click=randomize_seed)
    st.markdown("**Suche**")
    gesperrt = n > C.N_LIVE_MAX
    aufbau = st.selectbox("Löser und Kodierung", list(C.AUFBAU_LABELS), format_func=C.AUFBAU_LABELS.get, key="aufbau_select", disabled=gesperrt,
                          help="CP-SAT mit Paartabelle, CP-SAT mit onehot-Kodierung oder HiGHS (gemischt-ganzzahlig). Nicht abgestimmt: Standardeinstellungen, ein Faden.")
    zeit = st.slider("Zeitgrenze (s)", *bounds("zeit_slider"), key="zeit_slider", disabled=gesperrt,
                     help="Nach dieser Zeit endet die Suche mit „unbekannt“ (höchstens 10 s je Klick, Modellbau eingerechnet).")
    grenze = st.select_slider("Konflikt- bzw. Knotengrenze", C.GRENZE_OPTIONEN, key="grenze_select", disabled=gesperrt,
                              format_func=lambda g: "keine" if g == 0 else ev.tausend(g),
                              help="Konflikte bei CP-SAT, Knoten bei HiGHS; ist die Grenze erreicht, lautet der Ausgang „unbekannt“.")
    if gesperrt:
        st.caption(f"Löser, Zeit- und Konfliktgrenze sind für n > {C.N_LIVE_MAX} gesperrt: dort gilt die eingefrorene Messung.")
    st.markdown("**Experiment „Start- gegen Zieldichte“**")
    q = st.slider("Dichte q des Startzustands (%)", *bounds("q_slider"), step=round(100 * C.Q_STEP), key="q_slider", format="%d %%",
                  help=f"Dichte des Zustands x₀, dessen Bild y = F(x₀) gelöst wird (live auf dem {C.N_Q_LIVE}×{C.N_Q_LIVE}-Torus).")

sync_query_params({"n_slider": int(n), "p_slider": int(p), "seed_input": int(seed), "aufbau_select": aufbau, "zeit_slider": int(zeit), "grenze_select": int(grenze), "q_slider": int(q)})

y = ev.ziel_zustand(int(n), int(p), int(seed))
vorwaerts_us = _vorwaerts_us(int(n), int(p), int(seed))

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis: Hat dieser Zustand einen Vorgänger?")
st.caption(f"Zielzustand y: {n}×{n}-Torus, Zufallszustand mit p = {ev.de(p / 100, 2)} (tatsächliche Dichte {ev.de(L.dichte(y), 3)}), Zufalls-Seed {seed}. "
           f"Löser: {C.AUFBAU_LABELS[aufbau]}; ein Faden, Zeitgrenze {zeit} s.")
res = None
if n <= C.N_LIVE_MAX:
    with st.spinner(f"Der Löser rechnet (Zeitgrenze {zeit} s, ein Faden) …"):
        res = _suche(int(n), int(p), int(seed), aufbau, int(zeit), int(grenze))
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Ausgang", AUSGANG_TEXT[res.ausgang])
    m2.metric(f"Aufwand ({res.einheit})", ev.tausend(res.aufwand) if res.aufwand is not None else "–")
    m3.metric("Sekunden", ev.de(res.sekunden, 2), help="Wanduhr eines Fadens auf diesem Rechner; die Sekunden schwanken mit der Auslastung.")
    m4.metric("Vorwärtsprobe", "F(x) = y" if res.probe_ok else ("–" if res.probe_ok is None else "verletzt"), help="Unabhängiger Prüfer: der Vorwärtsschritt aus dem gefundenen x muss y ergeben.")
    c1, c2, c3 = st.columns(3)
    c1.plotly_chart(V.grid_figure(y, "Zielzustand y"), width="stretch", key="grid_y")
    if res.ausgang == S.GEFUNDEN and res.x is not None:
        c2.plotly_chart(V.grid_figure(res.x, "gefundener Vorgänger x"), width="stretch", key="grid_x")
        c3.plotly_chart(V.grid_figure(L.schritt(res.x), "Probe: F(x)"), width="stretch", key="grid_fx")
    else:
        c2.info("Kein Vorgänger gezeigt: " + ("der Löser hat keinen gefunden." if res.ausgang != S.KEIN_VORGAENGER else "es gibt keinen."))
    st.caption("● lebendige Zelle, leer: tote Zelle. Dunkle Zellen tragen zusätzlich das Zeichen ●, die Information steckt nicht nur in der Farbe.")
    if n <= T.N_MAX_APP:
        zahl = _vorgaenger_zahl(int(n), int(p), int(seed))
        st.caption(f"Zahl **aller** Vorgänger dieses Zustands (Zeilen-Transfermatrix, exakt): **{ev.tausend(zahl)}** von {ev.tausend(1 << (n * n))} möglichen Zuständen.")
        if res.ausgang == S.KEIN_VORGAENGER and zahl != 0:
            st.error(f"Widerspruch: der Löser meldet „kein Vorgänger“, die Zählung findet {zahl}. Das Ergebnis ist nicht verlässlich.")
        if res.ausgang == S.GEFUNDEN and zahl == 0:
            st.error("Widerspruch: der Löser meldet einen Vorgänger, die Zählung findet keinen. Das Ergebnis ist nicht verlässlich.")
    kind, text = ev.verdict_suche(res, int(n), int(p), aufbau, zeit, int(grenze))
else:
    st.plotly_chart(V.grid_figure(y, "Zielzustand y"), width="stretch", key="grid_y_gross")
    kind, text = ev.verdict_eingefroren(int(n), int(p))

st.markdown("## ❓ Kernfrage: Hat der Zustand einen Vorgänger, und was kostet die Antwort?")
getattr(st, kind)(text)
st.caption(f"Ein Vorwärtsschritt auf diesem Torus dauert hier {ev.de(vorwaerts_us, 0)} µs (Median von 200 Aufrufen, np.roll); die Suche rückwärts braucht Konflikte und Sekunden.")

st.markdown("---")

# --- Experiment 1: Wahrheit -------------------------------------------------------------------------------------------------------------

tab = ev.tabellen()
st.subheader("🔬 Experiment 1: Wahrheit durch Auszählen – wer hat keinen Vorgänger?")
st.caption("Alle Zustände des 3×3-, 4×4- und 5×5-Torus (2⁹, 2¹⁶ und 2²⁵ Zustände) durch die bitparallele Aufzählung; der Anteil bei Dichte p ist exakt (Summe über die Zahl lebender Zellen). "
           "Der 5×5-Torus ist eingefroren (Aufzählung rund 3 s auf dem Entwicklungsrechner, 240 MiB), 3×3 und 4×4 rechnet die App live.")
st.plotly_chart(V.exakt_figure(int(p)), width="stretch", key="exakt_chart")
kind, text = ev.verdict_exakt(int(p))
getattr(st, kind)(text)
z3 = tab["exakt"]["3"]
st.markdown(f"**3×3-Torus zum Anklicken.** Setzen Sie ein Muster y (Häkchen = lebendig) und sehen Sie alle Vorgänger. Im Bild von F liegen {z3['bild']} von {z3['zustaende']} Zuständen "
            f"(= 2 + C(9,4) = {2 + math.comb(9, 4)}), die übrigen {z3['gaerten']} sind Gärten Eden.")
for i in range(3):
    st.session_state.setdefault(f"z3_{i}0", i < 2)
    st.session_state.setdefault(f"z3_{i}1", i < 2)
    st.session_state.setdefault(f"z3_{i}2", False)
spalten = st.columns(3)
muster = [[False] * 3 for _ in range(3)]
for i in range(3):
    for j in range(3):
        muster[i][j] = spalten[j].checkbox(f"Zeile {i + 1}, Spalte {j + 1} lebendig", key=f"z3_{i}{j}")
y3 = [[int(v) for v in zeile] for zeile in muster]
code3 = E.code_von(y3)
vorg = _vorgaenger_3x3(code3)
k3 = sum(sum(zeile) for zeile in y3)
if not vorg:
    st.info(f"Das Muster mit {k3} lebenden Zellen hat **keinen Vorgänger** (Garten Eden): unter allen 512 Zuständen erzeugt keiner dieses y.")
else:
    st.success(f"Das Muster mit {k3} lebenden Zellen hat **{len(vorg)} Vorgänger** (Aufzählung aller 512 Zustände). Gezeigt: die ersten {min(len(vorg), 6)}.")
    zeigen = st.columns(min(len(vorg), 6))
    for spalte, c in zip(zeigen, vorg[:6]):
        spalte.code(L.text_bild(E.feld_von(c, 3)), language=None)
if k3 == 4 and vorg:
    st.caption("Genau vier lebende Zellen: das Muster ist sein eigener einziger Vorgänger (ein Still Life), auf dem 3×3-Torus für jedes Muster dieser Größe; das liegt an K9, nicht an der Regel allein.")

st.markdown("---")

# --- Experiment 2: Aufwand gegen n -------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Vorwärts billig, rückwärts nicht – der Aufwand wächst mit n")
st.caption("Median der Konflikte von CP-SAT (Tabelle, ein Faden, Zeitgrenze 30 s) bei Zufallszuständen mit p = 0,5; n = 4, 5, 9, 10 eingefroren aus der Stufe „aufwand“, n = 6 bis 8 aus der Messzelle p = 0,5 des Experiments 3.")
st.plotly_chart(V.aufwand_figure(), width="stretch", key="aufwand_chart")
kind, text = ev.verdict_aufwand(vorwaerts_us)
getattr(st, kind)(text)
st.table([{"n": z["n"], "Zustände": z["m"], "gefunden": z["gefunden"], "kein Vorgänger": z["ohne"], "unbekannt": z["unbekannt"],
           "Konflikte (Median)": ev.tausend(round(z["konf_med_alle"])), "Sekunden (Median)": ev.de(z["sek_med"], 2)} for z in tab["aufwand"]])

st.markdown("---")

# --- Experiment 3: Dichte -----------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Die Dichte als Regler – Anteil ohne Vorgänger und Aufwand gegen p")
st.caption("n = 4 und 5 exakt (Linien), n = 6 bis 8 gemessen (Punkte mit Standardfehler; 150, 100 und 60 Zufallszustände je Zelle, Raster 0,05, 30 s Grenze, eingefroren). "
           "Rechts der Median der Konflikte, getrennt nach Ausgang, nur Zellen mit mindestens 10 Fällen je Ausgang.")
st.plotly_chart(V.dichte_figure(), width="stretch", key="dichte_chart")
kind, text = ev.verdict_dichte(int(p))
getattr(st, kind)(text)
st.markdown(f"**Wo der Anteil 0,5 erreicht** (p_halb: n = 4, 5 exakt auf dem Raster 0,01, n = 6 bis 8 linear interpoliert auf dem Raster 0,05): {ev.p_halb_text()}. "
            f"**Median der Konflikte bei diesem Löser: ohne Vorgänger größer als mit** (Zellen mit mindestens 10 Fällen je Ausgang; die Gruppen sind verschiedene Zustände, die Zellen nicht unabhängig): {ev.beweis_teurer_text()} Zellen.")
pl_text = ev.plateau_text()
if pl_text:
    st.markdown("**Aufwand bei n = 6 gegen p.** " + pl_text)

st.markdown("---")

# --- Experiment 4: Start- gegen Zieldichte -----------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Falle – Dichte des Start- gegen Dichte des Zielzustands")
st.caption("Ein **Bild** y = F(x₀) eines Zufallszustands x₀ (Dichte q) hat sicher einen Vorgänger, und seine Dichte ist **nicht** q. Verglichen wird der Aufwand mit einem Zufallszustand ähnlicher Dichte (gezogen mit der mittleren Dichte der Bilder; er enthält auch Zustände ohne Vorgänger) "
           "(n = 8, 40 Zustände je Zelle, eingefroren; n = 10, q = 0,3 mit 16).")
st.plotly_chart(V.planted_figure(), width="stretch", key="planted_chart")
kind, text = ev.verdict_planted(int(q))
getattr(st, kind)(text)
kind, text = ev.verdict_planted_negativ()
getattr(st, kind)(text)


def _rechne_planted():
    x0, yb = ev.bild_zustand(C.N_Q_LIVE, int(q), int(seed))
    zufall = ev.ziel_zustand(C.N_Q_LIVE, round(100 * L.dichte(yb)), int(seed) + 1)
    return (L.dichte(yb), S.suche_vorgaenger(yb, "tabelle", C.ZEIT_KNOPF_PLANTED), L.dichte(zufall), S.suche_vorgaenger(zufall, "tabelle", C.ZEIT_KNOPF_PLANTED))


def _zeige_planted(r):
    d_bild, r_bild, d_zufall, r_zufall = r
    st.markdown(f"**Live, {C.N_Q_LIVE}×{C.N_Q_LIVE}-Torus, q = {ev.de(q / 100, 2)}, Zufalls-Seed {seed}** (ein einzelnes Paar, kein Beleg für eine Regel): "
                f"Bild (Dichte {ev.de(d_bild, 3)}): {_zeile(r_bild)}. Zufallszustand (Dichte {ev.de(d_zufall, 3)}): {_zeile(r_zufall)}.")


_live_knopf("planted", f"▶ Live: ein Bild und ein Zufallszustand ähnlicher Dichte lösen ({C.N_Q_LIVE}×{C.N_Q_LIVE})", (int(q), int(seed)), _rechne_planted, _zeige_planted,
            hilfe=f"Zwei Läufe, Zeitgrenze {C.ZEIT_KNOPF_PLANTED:.0f} s je Zustand, CP-SAT Tabelle.")

st.markdown("---")

# --- Experiment 5: unbekannt ---------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 5: Grenze – wo die Suche „unbekannt“ endet")
st.caption("n = 12 und 14, p = 0,3 und 0,5, CP-SAT Tabelle, 30 s Grenze (eingefroren, je 10 bis 12 Zufallszustände). „Unbekannt“ zählt nie als „kein Vorgänger“.")
st.plotly_chart(V.gross_figure(), width="stretch", key="gross_chart")
kind, text = ev.verdict_gross()
getattr(st, kind)(text)
st.table([{"n": z["n"], "p": ev.de(z["p"], 1), "Zustände": z["m"], "gefunden": z["gefunden"], "kein Vorgänger": z["ohne"], "unbekannt": z["unbekannt"],
           "Konflikte (Median)": ev.tausend(round(z["konf_med_alle"])), "Konflikte je Sekunde": ev.tausend(round(z["konf_je_sek"]))} for z in tab["gross"]])


def _rechne_gross():
    return S.suche_vorgaenger(ev.ziel_zustand(C.N_GROSS_LIVE, int(p), int(seed)), "tabelle", C.ZEIT_KNOPF)


def _zeige_gross(r):
    st.markdown(f"**Live, {C.N_GROSS_LIVE}×{C.N_GROSS_LIVE}-Torus, p = {ev.de(p / 100, 2)}, Zufalls-Seed {seed}, Zeitgrenze {C.ZEIT_KNOPF:.0f} s:** {_zeile(r)}. "
                + ("Die Grenze war zu knapp: das ist keine Aussage über die Existenz." if r.ausgang == S.UNBEKANNT else ""))


_live_knopf("gross", f"▶ Live: einen {C.N_GROSS_LIVE}×{C.N_GROSS_LIVE}-Zustand mit {C.ZEIT_KNOPF:.0f} s Grenze lösen", (int(p), int(seed)), _rechne_gross, _zeige_gross,
            hilfe=f"Ein Lauf, Zeitgrenze {C.ZEIT_KNOPF:.0f} s. Nutzt die Dichte p und den Zufalls-Seed der Seitenleiste.")

st.markdown("---")

# --- Experiment 6: Kodierung und Löser ----------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 6: Kodierung und Löser – Konflikte sind keine Zeit")
st.caption("Drei Aufbauten auf denselben Zuständen (p = 0,5; n = 6 und 7 mit 20, n = 8 mit 10 Zuständen; Standardeinstellungen, ein Faden, nicht abgestimmt, eingefroren). "
           "Die Aussage gilt für diese drei Aufbauten, kein Urteil über Constraint Programming gegen gemischt-ganzzahlige Optimierung.")
st.plotly_chart(V.kodierung_figure(), width="stretch", key="kodierung_chart")
for z in tab["kodierung"]:
    kind, text = ev.verdict_kodierung(z["n"])
    st.markdown(f"**n = {z['n']}:** " + text)


def _rechne_kodierung():
    yk = ev.ziel_zustand(C.N_KODIERUNG_LIVE, 50, int(seed))
    return {a: S.suche_vorgaenger(yk, a, C.ZEIT_KNOPF_KODIERUNG) for a in C.AUFBAU_LABELS}


def _zeige_kodierung(r):
    st.markdown(f"**Live, {C.N_KODIERUNG_LIVE}×{C.N_KODIERUNG_LIVE}-Torus, p = 0,50, Zufalls-Seed {seed}:** " + "; ".join(f"{C.AUFBAU_LABELS[a]}: {_zeile(v)}" for a, v in r.items()) + ".")


_live_knopf("kodierung", f"▶ Live: einen Zustand mit allen drei Aufbauten lösen ({C.N_KODIERUNG_LIVE}×{C.N_KODIERUNG_LIVE}, p = 0,5)", (int(seed),), _rechne_kodierung, _zeige_kodierung,
            hilfe=f"Drei Läufe, Zeitgrenze {C.ZEIT_KNOPF_KODIERUNG:.0f} s je Aufbau. Nutzt den Zufalls-Seed der Seitenleiste; Dichte fest 0,5.")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Kleiner Torus als Modell** (n ≤ 10, Rand umlaufend, Moore-Nachbarschaft, synchron) | Auf dem 3×3-Torus sind die acht Nachbarn alle anderen Zellen (K9): jedes Vierer-Muster ist ein Still Life. Der Anteil ohne Vorgänger ist über n nicht monoton. Andere Ränder, Nachbarschaften und Regeln sind nicht gemessen. | Zustandsgraphen kleiner Tori: Demo „Lebensspiel“ |
| **Zufallszustände statt gebauter Muster** | Die Literatur zeigt NP- bzw. coNP-Vollständigkeit für gebaute Muster endlicher Träger auf der unendlichen Ebene (aus der Literatur, Zusammenfassung gelesen). Hier wird nur gemessen, was ein Löser bei Zufallszuständen auf kleinen Tori kostet; ob das Muster hält, ist offen. | [Zufalls-3-SAT und seine Schwelle](https://sebastianhanisch-sat-phasenuebergang-demo.streamlit.app/) |
| **30 s Zeitgrenze, ein Faden, Standardeinstellungen** | Bei n = 12 und 14 endet die Suche oft mit „unbekannt“ (gemessen: @@GROSS@@); mehr Zeit, mehrere Fäden oder abgestimmte Kodierungen können das ändern. „Unbekannt“ ist keine Aussage. | – |
| **Diese Kodierung, diese Löser** | Konflikte, Knoten und Sekunden sind verschiedene Zähleinheiten; die Rangfolge der Aufbauten gilt für die gemessenen Zustände (n = 6 bis 8, p = 0,5). | – |
| **Rückwärts als Existenzfrage** | Ein gefundener Vorgänger ist einer von möglicherweise sehr vielen (3×3, alles lebend: 84). Muster mit Zielfunktion, etwa ein Still Life mit möglichst vielen Zellen, sind eine andere Aufgabe. | Demo „Still Life“ |
| **Diskretes inverses Problem** | Die Vorwärtsabbildung löscht Information diskret (sie ist nicht injektiv), nicht stetig; Regularisierung hilft hier nicht. | [Schlecht gestellte Probleme](https://sebastianhanisch-schlecht-gestellt-demo.streamlit.app/) |
| **Modell, keine Wirklichkeit** | Die Zustände sind erfundene Zufallszustände eines Zellularautomaten; es gibt keine Aussage über Lebewesen, Wälder oder Straßen. | – |
""".replace("@@GROSS@@", ev.gross_zaehlung())
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist ein Zielzustand $y$ auf dem $n\times n$-Torus; gesucht ist ein Vorgänger $x$ mit $F(x)=y$ (oder der Beweis, dass keiner existiert).

| Symbol | Bedeutung |
|---|---|
| $x_{ij}, y_{ij} \in \{0,1\}$ | Zelle $(i,j)$ von Vorgänger und Zielzustand (1 lebendig) |
| $s_{ij}(x)$ | Zahl der lebenden Nachbarn von Zelle $(i,j)$ (acht Nachbarn, Indizes modulo $n$) |
| $F$ | Vorwärtsschritt der Regel B3/S23 |
| $Z(1), Z(0)$ | erlaubte Paare $(x_{ij}, s_{ij})$ für Zielwert 1 bzw. 0 |
| $E_k$ | Zahl der Gärten Eden mit genau $k$ lebenden Zellen |
| $p$ | Dichte des Zielzustands (Bernoulli) |

**Vorwärtsregel.**

$$s_{ij}(x)=\sum_{(a,b)\ne(0,0)} x_{(i+a)\bmod n,\;(j+b)\bmod n}$$

$$F(x)_{ij}=\begin{cases}1 & s_{ij}(x)=3\\ x_{ij} & s_{ij}(x)=2\\ 0 & \text{sonst}\end{cases}$$

**Vorgängersuche als Erfüllbarkeitsaufgabe** (keine Zielfunktion): finde $x\in\{0,1\}^{n\times n}$ mit

$$(x_{ij},\,s_{ij}(x))\in Z(y_{ij})\quad\text{für alle } (i,j),\qquad Z(1)=\{(0,3),(1,2),(1,3)\},\quad |Z(0)|=15 .$$

Beim Aufbau „onehot“ steht je Zelle $s_{ij}=\sum_{k=0}^{8} k\,z_{ij,k}$ mit $\sum_k z_{ij,k}=1$, und für jedes verbotene Paar $(x,k)$ gilt die Implikation $z_{ij,k}=1\Rightarrow x_{ij}\neq x$.

**Zahl der Vorgänger** (Zeilen-Transfermatrix; $T_r$ hat $4^n$ Zeilen und Spalten, ein Eintrag 1 für jeden erlaubten Übergang zweier Zeilenpaare):

$$|F^{-1}(y)|=\operatorname{tr}\bigl(T_{y_0}\,T_{y_1}\cdots T_{y_{n-1}}\bigr)$$

**Anteil ohne Vorgänger bei Bernoulli($p$)-Zuständen** (aus der Aufzählung, $N=n^2$):

$$A_n(p)=\sum_{k=0}^{N}E_k\,p^{k}(1-p)^{N-k}$$

**Warum es Gärten Eden gibt.** $F$ ist nicht injektiv: das leere Brett und eine einzelne lebende Zelle haben dasselbe Bild. Auf der endlichen Menge $\{0,1\}^N$ ist $F$ dann nicht surjektiv:

$$|F(\{0,1\}^N)|<2^N\ \Longrightarrow\ \text{es gibt Zustände ohne Vorgänger.}$$

**Aufwand.** Der Löser zählt Konflikte (CP-SAT) bzw. Knoten (HiGHS); das geometrische Mittel des Median-Verhältnisses je Schritt in $n$ ist $(M_{10}/M_{4})^{1/6}$ mit dem Median $M_n$ der Konflikte über alle Zustände, auch bei sich änderndem Anteil ohne Vorgänger; es ist kein Wachstumsgesetz.

**Literatur** (aus der Literatur; vor Veröffentlichung am Original zu prüfen): Salo, Törmä: Structure and computability of preimages in the Game of Life (arXiv 2308.10198v2; Zusammenfassung und Einleitung gelesen; die erste Fassung hieß „Computing backwards with Game of Life, part 1: wires and circuits“): NP-Vollständigkeit der Vorgängersuche und coNP-Vollständigkeit der Orphans für gebaute Muster auf der unendlichen Ebene. Bain: Time-Reversal in Conway's Life as SAT (LNCS 4830, 2007), nur als Suchtreffer bekannt, nicht gelesen.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
