"""Ansichtstests mit Streamlits AppTest (der Vorlagen-Rauchtest steht in test_app.py): Standardansicht, jede Auswahloption, die Kombinationen aller Minima und Maxima, jedes Preset mit
seiner erwarteten Verdikt-Zeile, die eingefrorene Ansicht (n = 9, 10), der 3×3-Torus zum Anklicken und die Live-Knöpfe. Kein Test hängt an einer Laufzeit."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import vrg_constants as C
import vrg_presets as P

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _verdikt_texte(at):
    return [e.value for e in list(at.success) + list(at.info) + list(at.warning) + list(at.error)]


def _metric(at, label):
    return next(m.value for m in at.metric if m.label == label)


def test_standardansicht_zeigt_einen_geprueften_vorgaenger():
    at = _fresh_app()
    assert _metric(at, "Ausgang") == "gefunden" and _metric(at, "Vorwärtsprobe") == "F(x) = y"
    assert any("Vorgänger gefunden" in t for t in _verdikt_texte(at))
    assert not at.error


@pytest.mark.parametrize("key,werte", [("aufbau_select", list(C.AUFBAU_LABELS)), ("grenze_select", list(C.GRENZE_OPTIONEN))])
def test_jede_option_der_auswahlregler_laeuft(key, werte):
    for wert in werte:
        at = _fresh_app()
        (at.sidebar.selectbox(key=key) if key == "aufbau_select" else at.sidebar.select_slider(key=key)).set_value(wert).run(timeout=TIMEOUT)
        assert not at.exception, (key, wert, [str(e) for e in at.exception])
        assert at.metric, "Ergebnisblock fehlt"


def test_alle_minima_und_alle_maxima_zugleich():
    for kante in ("lo", "hi"):
        at = _fresh_app()
        for state_key, spec in P.SETTING_SPECS.items():
            if spec.options is not None:
                wert = spec.options[0 if kante == "lo" else -1]
            else:
                wert = spec.lo if kante == "lo" else spec.hi
            for art in ("slider", "number_input", "selectbox", "select_slider"):
                try:
                    getattr(at.sidebar, art)(key=state_key).set_value(wert)
                    break
                except KeyError:
                    continue
        at.run(timeout=TIMEOUT)
        assert not at.exception, (kante, [str(e) for e in at.exception])


def test_8x8_mit_kurzer_zeitgrenze_und_highs_endet_ohne_fehler_und_nie_mit_falschem_beweis():
    at = _fresh_app()
    at.sidebar.slider(key="n_slider").set_value(8)
    at.sidebar.slider(key="p_slider").set_value(50)
    at.sidebar.slider(key="zeit_slider").set_value(1)
    at.sidebar.selectbox(key="aufbau_select").set_value("highs")
    at.run(timeout=TIMEOUT)
    assert not at.exception
    assert _metric(at, "Ausgang") in ("gefunden", "kein Vorgänger (bewiesen)", "unbekannt")
    if _metric(at, "Ausgang") == "unbekannt":
        assert any("keine** Aussage" in t or "keine Aussage" in t for t in _verdikt_texte(at))


# ---------------------------------------------------------------------------------------------------------------- Presets
ERWARTUNG = {
    "Standardfall: 6×6, p = 0,30": ("Ausgang", {"gefunden"}, "Vorgänger gefunden"),
    "Garten Eden: 6×6, p = 0,50": ("Ausgang", {"kein Vorgänger (bewiesen)"}, "Garten Eden"),
    "Ohne Effekt: dünn besetzt, p = 0,10": ("Ausgang", {"gefunden"}, "Vorgänger gefunden"),
    "Kleinster Torus: 3×3": ("Ausgang", {"gefunden"}, "Vorgänger gefunden"),
    "Größer: 8×8 mit Zeitgrenze": ("Ausgang", {"gefunden", "kein Vorgänger (bewiesen)", "unbekannt"}, ""),
    "Anderer Löser: HiGHS": ("Ausgang", {"gefunden"}, "Vorgänger gefunden"),
}


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_zeigt_seine_erwartete_verdikt_zeile(name):
    at = _fresh_app()
    at.sidebar.button(key=f"preset_{name}").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    if name not in ERWARTUNG:                                   # eingefrorenes Preset: kein Löser, keine Metrik „Ausgang“
        assert not [m for m in at.metric if m.label == "Ausgang"]
        assert any("rechnet die App nicht live" in t for t in _verdikt_texte(at))
        return
    label, erlaubt, teil = ERWARTUNG[name]
    assert _metric(at, label) in erlaubt
    assert any(teil in t for t in _verdikt_texte(at))
    assert not at.error


def test_eingefrorene_ansicht_fuer_n_9_und_10_hat_keinen_loeser_aufruf_und_keinen_fehler():
    for n in (9, 10):
        at = _fresh_app()
        at.sidebar.slider(key="n_slider").set_value(n).run(timeout=TIMEOUT)
        assert not at.exception and not [m for m in at.metric if m.label == "Ausgang"]
        assert at.sidebar.selectbox(key="aufbau_select").disabled and at.sidebar.slider(key="zeit_slider").disabled


# ---------------------------------------------------------------------------------------------------------------- 3×3 zum Anklicken
def test_3x3_alle_lebend_hat_84_vorgaenger_und_fuenf_lebende_keinen():
    at = _fresh_app()
    for i in range(3):
        for j in range(3):
            at.checkbox(key=f"z3_{i}{j}").set_value(True)
    at.run(timeout=TIMEOUT)
    assert not at.exception and any("84 Vorgänger" in t for t in _verdikt_texte(at))
    for j in range(3):
        at.checkbox(key=f"z3_2{j}").set_value(False)            # unterste Zeile tot: sechs lebende Zellen
    at.checkbox(key="z3_00").set_value(False)
    at.checkbox(key="z3_01").set_value(False)                   # vier lebende Zellen
    at.run(timeout=TIMEOUT)
    assert any("1 Vorgänger" in t for t in _verdikt_texte(at))
    at.checkbox(key="z3_00").set_value(True).run(timeout=TIMEOUT)    # fünf lebende Zellen: nicht im Bild
    assert any("keinen Vorgänger" in t for t in _verdikt_texte(at))


# ---------------------------------------------------------------------------------------------------------------- Live-Knöpfe
@pytest.mark.parametrize("schluessel,erwartet", [("planted", "Bild (Dichte"), ("kodierung", "HiGHS, onehot"), ("gross", "12×12-Torus")])
def test_live_knopf_zeigt_ein_ergebnis(schluessel, erwartet):
    at = _fresh_app()
    at.button(key=f"knopf_{schluessel}").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert any(erwartet in m.value for m in at.markdown), erwartet


def test_permalink_uebernimmt_werte_und_begrenzt_sie():
    at = AppTest.from_file(APP_PATH)
    at.query_params["n"] = "4"
    at.query_params["p"] = "500"          # über der Grenze: wird auf 95 begrenzt
    at.query_params["aufbau"] = "onehot"
    at.query_params["grenze"] = "7"       # keine erlaubte Option: wird ignoriert
    at.run(timeout=TIMEOUT)
    assert not at.exception
    assert at.sidebar.slider(key="n_slider").value == 4 and at.sidebar.slider(key="p_slider").value == 95
    assert at.sidebar.selectbox(key="aufbau_select").value == "onehot" and at.sidebar.select_slider(key="grenze_select").value == C.DEFAULT_GRENZE
