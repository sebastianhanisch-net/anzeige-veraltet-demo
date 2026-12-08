"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: lädt app.py mit den Standardeinstellungen, klickt jeden Preset-Button, stellt jeden Regler der Seitenleiste
auf seinen kleinsten und größten Wert und besucht jeden Reiter, und prüft, dass kein Python-Fehler auftritt (insbesondere `StreamlitDuplicateElementId`: mehrere `st.plotly_chart`
ohne eindeutiges key=) und dass jeder Reiter seinen Inhalt zeigt."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import anz_constants as C
import anz_presets as P
import anz_texts as T

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
REGLER_ARTEN = ("select_slider", "number_input", "selectbox", "radio")


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at.sidebar, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(key)


def test_app_loads_without_exception():
    at = _fresh_app()
    assert at.title and "Wartezeit-Anzeige" in at.title[0].value


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_every_preset_click_does_not_raise_and_jumps_to_its_reiter(name):
    at = _fresh_app()
    at.sidebar.button(key=f"preset_{name}").click().run(timeout=TIMEOUT)
    assert not at.exception, (name, [str(e) for e in at.exception])
    assert at.session_state[P.ANSICHT_KEY] == C.PRESET_REITER[name]


def test_der_seed_button_ist_der_erste_button_nach_den_presets_und_setzt_den_zufalls_seed(monkeypatch):
    monkeypatch.setattr(P.random, "randint", lambda lo, hi: 4242)
    at = _fresh_app()
    knopf = at.sidebar.button[len(C.PRESETS)]
    assert knopf.label.startswith("🎲")
    knopf.click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert at.session_state["seed_input"] == 4242


@pytest.mark.parametrize("state_key", list(P.SETTING_SPECS))
def test_every_regler_at_its_min_and_max_does_not_raise(state_key):
    spec = P.SETTING_SPECS[state_key]
    for rand in (spec.lo, spec.hi):
        at = _fresh_app()
        _regler(at, state_key).set_value(rand).run(timeout=TIMEOUT)
        assert not at.exception, (state_key, rand, [str(e) for e in at.exception])


@pytest.mark.parametrize("reiter", C.REITER)
def test_every_reiter_shows_its_content_and_every_form_runs(reiter):
    at = _fresh_app()
    at.session_state[P.ANSICHT_KEY] = reiter
    at.run(timeout=TIMEOUT)
    assert not at.exception, (reiter, [str(e) for e in at.exception])
    assert any(T.REITER_FRAGEN[reiter] in c.value for c in at.caption)
    assert len(at.get("plotly_chart")) >= 1
    # jede Form der Tafel im Einzellauf und im Reiter
    for form in C.FORMEN:
        _regler(at, "form_select").set_value(form).run(timeout=TIMEOUT)
        assert not at.exception, (reiter, form, [str(e) for e in at.exception])


def test_reiter_wechsel_behaelt_die_regler_und_der_einzellauf_zeigt_ein_verdikt():
    at = _fresh_app()
    _regler(at, "t_slider").set_value(8.0).run(timeout=TIMEOUT)
    at.session_state[P.ANSICHT_KEY] = "gestaltung"
    at.run(timeout=TIMEOUT)
    assert at.session_state["t_slider"] == 8.0 and not at.exception
    texte = [m.value for m in at.markdown] + [i.value for i in at.info] + [w.value for w in at.warning] + [s.value for s in at.success]
    assert any("Ihr Szenario (" in t for t in texte)
