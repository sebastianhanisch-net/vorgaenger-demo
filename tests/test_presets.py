"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, und jedes Preset zeigt, was sein Name sagt (der Fall wird nachgelöst)."""

import numpy as np
import pytest

import vrg_constants as C
import vrg_evaluation as ev
import vrg_loeser as S
import vrg_presets as P

ERSTES = next(iter(C.PRESETS))


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP) == set(C.PRESET_ORDER) and list(C.PRESETS) == list(C.PRESET_ORDER)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_slider_bounds():
    for preset in C.PRESETS.values():
        assert C.N_MIN <= preset["n"] <= C.N_MAX and C.P_MIN <= preset["p"] <= C.P_MAX and C.Q_MIN <= preset["q"] <= C.Q_MAX
        assert 0 <= preset["seed"] <= C.SEED_MAX and C.ZEIT_MIN <= preset["zeit"] <= C.ZEIT_MAX
        assert preset["aufbau"] in C.AUFBAU_LABELS and preset["grenze"] in C.GRENZE_OPTIONEN


def test_ein_preset_setzt_jeden_regler_auch_den_ohne_eintrag():
    """Ein Preset ohne Eintrag für einen Regler meint dessen Standardwert (`preset_wert`), und jeder Regler hat einen Eintrag in SETTING_SPECS."""
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)
    C.PRESETS["_teil"] = {"n": 4}
    try:
        C.PRESET_HELP["_teil"] = "x"
        for key, state_key in P.PRESET_KEYS.items():
            erwartet = 4 if key == "n" else P.SETTING_SPECS[state_key].default
            assert P.preset_wert("_teil", key) == erwartet
    finally:
        del C.PRESETS["_teil"], C.PRESET_HELP["_teil"]


def test_default_preset_equals_the_default_settings():
    for key, state_key in P.PRESET_KEYS.items():
        assert P.preset_wert(ERSTES, key) == P.SETTING_SPECS[state_key].default, key


def test_prozent_regler_haben_ganze_prozent_als_werte():
    for key in ("p", "q"):
        for name in C.PRESETS:
            assert P.preset_wert(name, key) == round(100 * C.PRESETS[name][key])


def _preset_loesung(name):
    pr = C.PRESETS[name]
    y = ev.ziel_zustand(pr["n"], round(100 * pr["p"]), pr["seed"])
    return y, S.suche_vorgaenger(y, pr["aufbau"], float(max(pr["zeit"], 5)))


def test_jedes_preset_zeigt_was_sein_name_sagt():
    for name in C.PRESETS:
        pr = C.PRESETS[name]
        if pr["n"] > C.N_LIVE_MAX:
            continue
        y, res = _preset_loesung(name)
        if name.startswith("Standardfall") or name.startswith("Ohne Effekt") or name.startswith("Anderer Löser"):
            assert res.ausgang == S.GEFUNDEN and res.probe_ok, name
        elif name.startswith("Garten Eden"):
            assert res.ausgang == S.KEIN_VORGAENGER, name
        elif name.startswith("Kleinster Torus"):
            assert pr["n"] == 3 and res.ausgang == S.GEFUNDEN
        elif name.startswith("Größer"):
            assert pr["n"] == 8 and res.ausgang in (S.GEFUNDEN, S.KEIN_VORGAENGER, S.UNBEKANNT)
        else:
            pytest.fail(f"Preset {name} hat keine erwartete Zeile")


def test_preset_ohne_effekt_ist_dünn_und_der_fall_hat_keinen_garten_eden():
    pr = C.PRESETS["Ohne Effekt: dünn besetzt, p = 0,10"]
    assert pr["p"] == 0.10 and np.asarray(ev.ziel_zustand(pr["n"], 10, pr["seed"])).mean() < 0.3


def test_eingefrorenes_preset_liegt_ueber_der_live_grenze_und_anderer_loeser_nutzt_highs():
    assert C.PRESETS["Eingefroren: 10×10"]["n"] > C.N_LIVE_MAX
    assert C.PRESETS["Anderer Löser: HiGHS"]["aufbau"] == "highs"
