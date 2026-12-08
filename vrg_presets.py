"""Permalink (Begrenzen), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio).

Dichten stehen als ganze Prozent in den Reglern (p_slider = 30 heißt p = 0,30): so vergleicht `aktives_preset` ganze Zahlen und nie Gleitkommawerte."""

import random
from dataclasses import dataclass

import streamlit as st

import vrg_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    options: tuple | None = None


SETTING_SPECS = {
    "n_slider": SettingSpec("n", int, C.DEFAULT_N, C.N_MIN, C.N_MAX),
    "p_slider": SettingSpec("p", int, round(100 * C.DEFAULT_P), round(100 * C.P_MIN), round(100 * C.P_MAX)),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
    "aufbau_select": SettingSpec("aufbau", str, "tabelle", options=tuple(C.AUFBAU_LABELS)),
    "zeit_slider": SettingSpec("zeit", int, C.DEFAULT_ZEIT, C.ZEIT_MIN, C.ZEIT_MAX),
    "grenze_select": SettingSpec("grenze", int, C.DEFAULT_GRENZE, options=C.GRENZE_OPTIONEN),
    "q_slider": SettingSpec("q", int, round(100 * C.DEFAULT_Q), round(100 * C.Q_MIN), round(100 * C.Q_MAX)),
}
PRESET_KEYS = {"n": "n_slider", "p": "p_slider", "seed": "seed_input", "aufbau": "aufbau_select", "zeit": "zeit_slider", "grenze": "grenze_select", "q": "q_slider"}


def preset_wert(name: str, key: str):
    """Wert, den das Preset für den Regler `key` setzt (Dichten in Prozent); fehlt der Eintrag, gilt der Standardwert des Reglers."""
    spec = SETTING_SPECS[PRESET_KEYS[key]]
    wert = C.PRESETS[name].get(key, None)
    if wert is None:
        return spec.default
    return round(100 * wert) if key in ("p", "q") else wert


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt bzw. auf erlaubte Optionen geprüft."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param not in qp:
            continue
        try:
            value = spec.caster(qp[spec.url_param])
        except (ValueError, TypeError):
            continue
        if spec.options is not None:
            if value not in spec.options:
                continue
        else:
            if spec.lo is not None:
                value = max(spec.lo, value)
            if spec.hi is not None:
                value = min(spec.hi, value)
        st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt jeden Regler, auch den, zu dem das Preset nichts sagt (dann den Standardwert)."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = preset_wert(name, key)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None (zustandslos, jeder Regler aus SETTING_SPECS)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name in C.PRESETS:
        if all(st.session_state.get(state_key, spec.default) == preset_wert(name, preset_key_of[state_key]) for state_key, spec in SETTING_SPECS.items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden (setzt alle Regler):")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
