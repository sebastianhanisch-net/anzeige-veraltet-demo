"""Permalink (Begrenzen, Einrasten), Presets und Zufalls-Seed-Button.

Die Ansicht (Reiter) steht nicht in SETTING_SPECS: Sie gehört zu keinem Szenario. Ein Preset springt zu dem Reiter, in dem sein Fall gemessen ist
(`C.PRESET_REITER`), die Hervorhebung des aktiven Presets hängt aber nur an den Reglern. Die Ansicht wird in der Adresszeile mitgeführt (`ansicht`).
Jeder Regler wählt aus einer festen Liste von Werten (die Messreihen liegen auf diesem Raster); Werte aus der Adresszeile rasten auf den nächsten ein."""

import random
from dataclasses import dataclass

import streamlit as st

import anz_constants as C

ANSICHT_KEY = "anz_ansicht"


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    choices: tuple | None = None     # erlaubte Werte (Auswahlregler)
    lo: float | None = None          # sonst Grenzen (Zahlenfeld)
    hi: float | None = None

    def __post_init__(self):
        if self.choices is not None:
            object.__setattr__(self, "lo", self.choices[0])
            object.__setattr__(self, "hi", self.choices[-1])


SETTING_SPECS = {
    "n_slider": SettingSpec("n", int, C.DEFAULT_N, C.N_WAHL),
    "last_slider": SettingSpec("last", float, C.DEFAULT_LAST, C.LAST_WAHL),
    "raten_radio": SettingSpec("raten", str, C.DEFAULT_RATEN, C.RATEN_WAHL),
    "t_slider": SettingSpec("t", float, C.DEFAULT_T, C.T_WAHL),
    "a_slider": SettingSpec("a", float, C.DEFAULT_A, C.A_WAHL),
    "form_select": SettingSpec("form", str, C.DEFAULT_FORM, C.FORMEN),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, None, 0, C.SEED_MAX),
}
PRESET_KEYS = {"n": "n_slider", "last": "last_slider", "raten": "raten_radio", "t": "t_slider", "a": "a_slider", "form": "form_select", "seed": "seed_input"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default
    if ANSICHT_KEY not in st.session_state:
        st.session_state[ANSICHT_KEY] = C.REITER[0]


def aus_adresse(spec: SettingSpec, text):
    """Wert eines Adressparameters: bei Auswahlreglern der nächste erlaubte Wert (Texte nur bei exakter Übereinstimmung), sonst auf die Grenzen begrenzt; None, wenn unbrauchbar."""
    try:
        wert = spec.caster(text)
    except (ValueError, TypeError):
        return None
    if wert != wert:                                   # "nan"
        return None
    if spec.choices is not None:
        if spec.caster is str:
            return wert if wert in spec.choices else None
        return min(spec.choices, key=lambda c: (abs(c - wert), c))
    if spec.lo is not None:
        wert = max(spec.lo, wert)
    if spec.hi is not None:
        wert = min(spec.hi, wert)
    return spec.caster(wert)


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf das Raster der Regler eingerastet."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            wert = aus_adresse(spec, qp[spec.url_param])
            if wert is not None:
                st.session_state[state_key] = wert
    if qp.get("ansicht") in C.REITER:
        st.session_state[ANSICHT_KEY] = qp["ansicht"]
    st.session_state["permalink_loaded"] = True


def sync_query_params():
    """Die Adresszeile spiegelt die Konfiguration: Werte, die vom Standard abweichen, die Ansicht und der Zufalls-Seed."""
    try:
        neu = {}
        for state_key, spec in SETTING_SPECS.items():
            wert = st.session_state[state_key]
            if wert != spec.default or state_key == "seed_input":
                neu[spec.url_param] = str(wert)
        neu["ansicht"] = st.session_state[ANSICHT_KEY]
        if dict(st.query_params) != neu:
            st.query_params.from_dict(neu)
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)
    st.session_state[ANSICHT_KEY] = C.PRESET_REITER.get(name, st.session_state.get(ANSICHT_KEY, C.REITER[0]))


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen Standardwert) mit dem
    Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS, dann hebt auch seine Änderung die Markierung
    auf (tests/test_layout.py prüft das für jeden Regler)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
