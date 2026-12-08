"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, Verdikt je Preset (ein Preset ohne Effekt darf keinen Effekt melden)."""

import pytest

import anz_constants as C
import anz_daten as D
import anz_evaluation as E
import anz_presets as P


def test_every_preset_has_help_reiter_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP) == set(C.PRESET_REITER)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name] and C.PRESET_REITER[name] in C.REITER


def test_preset_values_are_on_the_regler_grid():
    for name, preset in C.PRESETS.items():
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            if spec.choices is not None:
                assert preset[key] in spec.choices, (name, key)
            else:
                assert spec.lo <= preset[key] <= spec.hi, (name, key)


def test_default_preset_equals_the_default_settings():
    assert E.Settings(**C.PRESETS["Standardfall (Voreinstellung)"]) == E.Settings()
    assert all(P.SETTING_SPECS[k].default == C.PRESETS["Standardfall (Voreinstellung)"][pk] for pk, k in P.PRESET_KEYS.items())


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_every_regler_grid_is_measured():
    """Jeder Wert der Regler liegt auf dem Raster der Messreihen: n, Last und T von Reiter 1, a von Reiter 2."""
    for n in C.N_WAHL:
        for last in C.LAST_WAHL:
            z = D.schwelle_zelle(n, last)
            assert z is not None and z["T"] == list(C.T_WAHL)
    assert list(D.laden("anteil")["a"]) == [0.0] + list(C.A_WAHL)


@pytest.mark.parametrize("name,erwartet", [
    ("Standardfall (Voreinstellung)", "warning"),                 # n = 4, Last 70 %, T = 4: schlechter als der Zufall
    ("Gegenfall: wenig Fahrgeschäfte, hohe Last", "success"),     # n = 2, Last 90 %, T = 4: weit unter der Schwelle von rund 11
    ("Ungleiche Fahrgeschäfte", "warning"),                       # T = 3: schlechter als die beste feste Aufteilung
])
def test_preset_verdikt_reiter_1(name, erwartet):
    p = C.PRESETS[name]
    if p["raten"] == "gleich":
        art, _ = E.verdict_schwelle(D.schwelle_zelle(p["n"], p["last"]), p["t"], D.laden("schwelle")["meta"])
    else:
        art, _ = E.verdict_ungleich(D.ungleich_zeile(p["last"]), p["t"])
    assert art == erwartet


def test_preset_verdikte_reiter_2_und_3():
    p = C.PRESETS["Nur ein kleiner Teil folgt"]
    art, text = E.verdict_anteil(D.laden("anteil"), p["t"], p["a"])
    assert art == "success" and "folgen 20 %" in text
    p = C.PRESETS["Gröbere Anzeige"]
    assert E.verdict_rund(D.laden("gestaltung")["rund"], p["t"])[0] == "success"
    p = C.PRESETS["Nur zwei zufällige Tafeln"]
    z = E.zwei_zeile(D.laden("gestaltung")["zwei"], p["n"], p["last"])
    assert E.verdict_zwei(z, p["t"])[0] == "success"
