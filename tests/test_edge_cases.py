"""Randfälle, an denen Kernroutinen erfahrungsgemäß brechen (DEMO-PLAYBOOK §12): ein einzelnes Fahrgeschäft, genau zwei, Gleichstände, Grenzen inklusive, ungültige Eingaben."""

import math

import pytest

import anz_core as K
import anz_evaluation as E
import anz_presets as P


def test_ein_einziges_fahrgeschaeft_ist_eine_mm1_schlange():
    """n = 1: es gibt nichts zu wählen; jede Regel liefert dieselbe Schlange. Gegen die Formel, im Band von vier Standardfehlern."""
    for regel in (K.Regel("live"), K.Regel("periodisch", T=3.0), K.Regel(a=0.0), K.Regel("lastk", k=5), K.Regel(q=2.0)):
        w = K.laeufe((1.0,), 0.6, regel, 8, 30000, 3000, 5000)
        m, se = K.mittel_se(w)
        assert abs(m - 0.6 / 0.4) <= 4 * se + 1e-9, (regel, m, se)


def test_genau_zwei_fahrgeschaefte_und_ein_besucher_nach_dem_einschwingen():
    assert K.lauf((1.0, 1.0), 1.0, K.Regel("live"), 2, 1, 7) >= 0.0          # genau ein gezählter Besucher: ein Wert, kein Fehler
    w = K.lauf((1.0, 1.0), 1.0, K.Regel("periodisch", T=2.0), 4000, 400, 7)
    assert math.isfinite(w) and w >= 0


def test_ungueltige_eingaben_werden_abgelehnt():
    with pytest.raises(ValueError):
        K.lauf((1.0, 1.0), 1.0, K.Regel(), 100, 100, 1)                     # kein Besucher nach dem Einschwingen
    with pytest.raises(ValueError):
        K.lauf((1.0, 1.0), 0.0, K.Regel(), 100, 10, 1)
    with pytest.raises(ValueError):
        K.lauf((1.0, 0.0), 1.0, K.Regel(), 100, 10, 1)
    with pytest.raises(ValueError):
        K.lauf((1.0, 1.0), 1.0, K.Regel(sicht="gestern"), 100, 10, 1)
    with pytest.raises(ValueError):
        K.regel_aus_form("x9", 1.0)


def test_k_groesser_als_die_zahl_der_eingestiegenen_und_leere_fahrgeschaefte():
    """Die Tafel aus den letzten k Wartezeiten mit k = 20 zu Beginn (noch keine 20 Einstiege): kein Fehler, endlicher Wert."""
    assert math.isfinite(K.lauf((1.0,) * 3, 1.5, K.Regel("lastk", k=20), 300, 5, 3))


def test_form_zu_regel_deckt_jede_form_der_auswahl_ab():
    import anz_constants as C
    for form in C.FORMEN:
        for T in (0.0, 4.0):
            r = K.regel_aus_form(form, T)
            assert r.a == 1.0
    assert K.regel_aus_form("verz", 0.0).sicht == "live"                    # Verzögerung 0 heißt aktueller Stand
    assert K.regel_aus_form("verz", 4.0) == K.Regel("verzoegert", delta=4.0)
    assert K.regel_aus_form("d2", 4.0) == K.Regel("periodisch", T=4.0, d=2)
    assert K.regel_aus_form("q6", 0.0) == K.Regel("live", q=6.0)


def test_ungleiche_raten_bei_zwei_fahrgeschaeften_sind_ein_instabiler_zufall():
    s = E.Settings(n=2, last=0.5, raten="ungleich")
    assert s.mu == (1.6, 0.4) and s.lam == pytest.approx(1.0)
    refs = E.referenzen(s)
    assert refs["gleich"] is None                                            # 0,5 Zulauf je Fahrgeschäft, das zweite schafft nur 0,4
    assert math.isfinite(refs["best"]) and refs["best"] < refs["raten"] + 1e-9


def test_adressparameter_rasten_auf_das_raster_ein():
    spec = P.SETTING_SPECS
    assert P.aus_adresse(spec["t_slider"], "5.2") == 6.0 and P.aus_adresse(spec["t_slider"], "5.0") == 4.0       # gleicher Abstand: der kleinere
    assert P.aus_adresse(spec["t_slider"], "-3") == 0.0 and P.aus_adresse(spec["t_slider"], "99") == 16.0
    assert P.aus_adresse(spec["n_slider"], "5") == 4 and P.aus_adresse(spec["n_slider"], "abc") is None
    assert P.aus_adresse(spec["raten_radio"], "ungleich") == "ungleich" and P.aus_adresse(spec["raten_radio"], "x") is None
    assert P.aus_adresse(spec["form_select"], "q6") == "q6" and P.aus_adresse(spec["form_select"], "q7") is None
    assert P.aus_adresse(spec["seed_input"], "-5") == 0 and P.aus_adresse(spec["seed_input"], "99999999") == 999999
    assert P.aus_adresse(spec["last_slider"], "nan") is None


def test_naechster_wert_bei_gleichem_abstand_der_groessere():
    import anz_daten as D
    assert D.naechster_wert((0.0, 2.0, 4.0, 8.0, 16.0), 6.0) == 8.0
    assert D.naechster_wert((0.0, 2.0, 4.0, 8.0, 16.0), 3.0) == 4.0
    assert D.naechster_wert((0.0, 2.0, 4.0, 8.0, 16.0), 100.0) == 16.0
