"""Verdikte an von Hand gesetzten Zeilen (DEMO-PLAYBOOK §12): jede Schwelle der Art und jede Zahl im Text steht hier.

Die Verdikte sind reine Funktionen (Art, Text) in `anz_evaluation.py`; die App ruft `getattr(st, Art)(Text)`. Die Zeilen unten sind erfunden und klein genug, um von Hand
nachzulesen; die Zahlen der echten Messreihen prüft `tests/test_claims.py`."""

import pytest

import anz_evaluation as E

META = {"laeufe": 12, "besucher_je_lauf": 100000}


def _zelle(w, se=0.01, zufall=7 / 3, T=(0.0, 1.0, 2.0, 3.0, 4.0)):
    return {"n": 4, "last": 0.7, "zufall": zufall, "T": list(T), "w": list(w), "se": [se] * len(T)}


# ------------------------------------------------------------------------------------------------------------------------------ Hilfsfunktionen

def test_zahlenformate_haben_dezimalkomma_und_tausenderpunkt():
    assert E.zahl(3.14159) == "3,14" and E.zahl(3.14159, 1) == "3,1" and E.zahl(10, 0) == "10"
    assert E.prozent(0.7) == "70 %" and E.prozent(0.4375, 1) == "43,8 %"
    assert E.ganz(100000) == "100.000" and E.ganz(40) == "40"
    assert E.tafel_zahl(None) == "instabil" and E.tafel_zahl(float("inf")) == "instabil" and E.tafel_zahl(2.5) == "2,50"


def test_vergleich_mit_band_ist_strikt_bei_zwei_standardfehlern():
    assert E.vergleich_mit_band(2.02, 0.01, 2.0) == "offen"            # genau 2 Standardfehler: noch offen
    assert E.vergleich_mit_band(2.0201, 0.01, 2.0) == "schlechter"
    assert E.vergleich_mit_band(1.98, 0.01, 2.0) == "offen"
    assert E.vergleich_mit_band(1.9799, 0.01, 2.0) == "besser"


# ------------------------------------------------------------------------------------------------------------------------------ Schwelle

def test_schwelle_interpoliert_linear_zwischen_den_gemessenen_werten():
    s = E.schwelle([0, 1, 2, 3, 4], [0.5, 1.0, 1.7, 2.2, 2.8], 7 / 3)
    assert s["art"] == "schnitt" and (s["lo"], s["hi"]) == (3, 4)
    assert s["tstar"] == pytest.approx(3 + (7 / 3 - 2.2) / (2.8 - 2.2))        # 3,2222


def test_schwelle_gleich_dem_zufall_liegt_am_oberen_ende_der_strecke():
    s = E.schwelle([0, 1, 2], [0.5, 1.0, 2.0], 2.0)
    assert s["art"] == "schnitt" and s["tstar"] == pytest.approx(2.0)


def test_schwelle_ohne_schnitt_und_schon_live_schlecht():
    assert E.schwelle([0, 1, 2], [0.5, 1.0, 1.5], 2.0) == {"art": "kein", "tstar": None, "bis": 2}
    assert E.schwelle([0, 1, 2], [2.0, 2.5, 3.0], 2.0)["art"] == "schon_live"


def test_verdikt_schwelle_warnt_bei_schlechter_als_zufall_und_nennt_jede_zahl():
    art, text = E.verdict_schwelle(_zelle([0.5, 1.0, 1.7, 2.2, 2.8]), 4.0, META)
    assert art == "warning"
    for teil in ("4 gleiche Fahrgeschäfte, Last 70 %", "gleichverteilter Zufall 2,33", "Tafel live 0,50", "bei T = 4 2,80", "ab T ≈ 3,2", "zwischen T = 3 und 4",
                 "12 Läufe zu je 100.000 Besuchern"):
        assert teil in text, teil


def test_verdikt_schwelle_erfolg_bei_besser_und_info_im_band():
    assert E.verdict_schwelle(_zelle([0.5, 1.0, 1.7, 2.2, 2.8]), 2.0, META)[0] == "success"
    art, text = E.verdict_schwelle(_zelle([0.5, 1.0, 1.7, 2.34, 2.8]), 3.0, META)          # 2,34 gegen 2,3333: im Band von 0,02
    assert art == "info" and "bei T = 3 2,34" in text


def test_verdikt_schwelle_ohne_schnitt_und_schon_live():
    art, text = E.verdict_schwelle(_zelle([0.1, 0.2, 0.3, 0.4, 0.5]), 4.0, META)
    assert art == "success" and "Bis T = 4 bleibt die Tafel besser" in text
    art, text = E.verdict_schwelle(_zelle([2.5, 2.6, 2.7, 2.8, 2.9]), 4.0, META)
    assert art == "warning" and "Schon die aktuelle Tafel" in text


def test_verdikt_exakt_nennt_beide_schwellen():
    art, text = E.verdict_exakt({"last": 0.5, "tstar": 3.8805}, {"art": "schnitt", "tstar": 3.8769})
    assert art == "info" and "Last 50 %" in text and "T* = 3,88" in text and "gibt 3,88" in text and "K = 40" in text
    assert "Simulation" not in E.verdict_exakt({"last": 0.5, "tstar": 3.8805}, None)[1]


# ------------------------------------------------------------------------------------------------------------------------------ Raster

def _raster():
    def x(sigma, w_gleich, w_best, w, se=0.1):
        return {"n": 3, "sigma": sigma, "mu": [1, 1, 1], "rho": 0.5, "w_gleich": w_gleich, "w_raten": 1.0, "w_best": w_best, "T": [0.0, 4.0], "w": w, "se": [se, se]}
    return {"meta": {"instanzen": 4, "laeufe": 6, "besucher_je_lauf": 40000},
            "stabilitaet": {"0.0": {"instanzen": 60, "instabil": 0}, "0.5": {"instanzen": 40, "instabil": 30}},
            "instanzen": [x(0.0, 1.0, 1.0, [0.5, 1.5]),            # bei T = 4 schlechter als beide
                          x(0.0, 1.0, 1.0, [0.5, 0.5]),            # besser als beide
                          x(0.5, None, 1.0, [0.5, 1.15]),          # Zufall instabil; gegen best: 1,15 gegen 1,0 mit Band 0,2: offen
                          x(0.5, 2.0, 0.9, [0.5, 1.0])]}           # gegen gleich besser, gegen best schlechter (1,0 gegen 0,9 plus 0,2: offen)


def test_auszaehlung_raster_zaehlt_gegen_beide_gegner():
    r = _raster()
    assert E.auszaehlung_raster(r, 4.0, "gleich") == {"schlechter": 1, "besser": 2, "offen": 0, "n": 3}     # die instabile Instanz fehlt
    assert E.auszaehlung_raster(r, 4.0, "best") == {"schlechter": 1, "besser": 1, "offen": 2, "n": 4}
    assert E.auszaehlung_nach_sigma(r, 4.0, 0.0)["n"] == 2 and E.auszaehlung_nach_sigma(r, 4.0, 0.5)["n"] == 1


def test_instabil_anteil_gesamt_und_nach_sigma():
    r = _raster()
    assert E.instabil_anteil(r) == (30, 100) and E.instabil_anteil(r, 0.5) == (30, 40) and E.instabil_anteil(r, 0.0) == (0, 60)


def test_verdikt_raster_nennt_zaehlungen_und_instabilen_anteil():
    art, text = E.verdict_raster(_raster(), 4.0)
    assert art == "info"          # gegen die beste feste Aufteilung: 1 schlechter, 1 besser: nicht mehr schlechter als besser
    for teil in ("4 Zufallsinstanzen", "6 Läufe zu 40.000 Besuchern", "T = 4", "in 1 von 4 Instanzen", "in 1 von 3 Instanzen", "30,0 % aller 100 Instanzen"):
        assert teil in text, teil
    r = _raster()
    r["instanzen"][1]["w"] = [0.5, 1.5]                              # jetzt zwei schlechter, eine besser (gegen best)
    assert E.verdict_raster(r, 4.0)[0] == "warning"


def test_verdikt_ungleich_schnitt_gegen_die_beste_aufteilung():
    z = {"last": 0.7, "w_gleich": None, "w_raten": 2.33, "w_best": 2.12, "T": [0.0, 2.0, 3.0], "w": [0.64, 1.97, 2.74], "se": [0.01, 0.01, 0.01]}
    art, text = E.verdict_ungleich(z, 3.0)
    assert art == "warning"
    for teil in ("Last 70 %", "gleichverteilter Zufall instabil", "nach Raten 2,33", "beste feste Aufteilung 2,12", "bei T = 3 2,74", "ab T ≈ 2,2"):
        assert teil in text, teil
    assert E.verdict_ungleich(z, 2.0)[0] == "success"


# ------------------------------------------------------------------------------------------------------------------------------ Anteil

def _anteil():
    return {"meta": {"n": 4, "last": 0.8, "laeufe": 12, "besucher_je_lauf": 100000}, "T": [0.0, 8.0], "a": [0.0, 0.2, 1.0],
            "w": [[4.0, 4.0], [2.2, 3.2], [1.0, 7.2]], "se": [[0.03, 0.03], [0.01, 0.015], [0.006, 0.04]],
            "gepaart": [{"T": 8.0, "astar": 0.2, "w_astar": 3.2, "se_astar": 0.015, "w_eins": 7.2, "se_eins": 0.04, "w_zufall": 4.0, "d_astar": -0.8, "se_d_astar": 0.03, "d_eins": 3.2, "se_d_eins": 0.05}]}


def test_bester_anteil_getrennt_bei_t_groesser_null_und_ohne_bei_live():
    assert E.bester_anteil(_anteil(), 8.0) == (0.2, 3.2, 0.015, True)
    assert E.bester_anteil(_anteil(), 0.0) == (1.0, 1.0, 0.006, False)       # live: a = 1 ist am besten (ohne getrennte Auswahl)


def test_verdikt_anteil_nennt_alle_zahlen():
    art, text = E.verdict_anteil(_anteil(), 8.0, 0.2)
    assert art == "success"
    for teil in ("4 gleiche Fahrgeschäfte, Last 80 %, T = 8", "gleichverteilter Zufall 4,00", "folgen alle Besucher der Tafel, wartet man 7,20", "folgen 20 %, 3,20",
                 "Im Rückblick am besten ist ein Anteil von 20 % (3,20", "12 Läufe zu je 100.000"):
        assert teil in text, teil
    art, text = E.verdict_anteil(_anteil(), 8.0, 1.0)
    assert art == "warning"                                                  # alle folgen: schlechter als der Zufall (7,2 gegen 4,0)
    art, text = E.verdict_anteil(_anteil(), 0.0, 1.0)
    assert art == "success" and "Der kleinste gemessene Wert liegt bei einem Anteil von 100 %" in text and "ohne getrennte Auswahl" in text


# ------------------------------------------------------------------------------------------------------------------------------ Gestaltung

def _rund():
    def z(q, T, w):
        return {"q": q, "T": T, "w": w, "se": 0.01, "d": 0.0, "se_d": 0.01}

    return {"last": 0.8, "zufall_formel": 4.0, "zufall_sim": 4.05, "se_zufall_sim": 0.05,
            "zellen": [z(0.0, 0.0, 0.96), z(6.0, 0.0, 2.07), z(12.0, 0.0, 3.2), z(0.0, 4.0, 4.07), z(6.0, 4.0, 2.48), z(12.0, 4.0, 3.2)]}


def test_verdikt_rund_hilft_bei_alter_tafel_und_nicht_bei_aktueller():
    art, text = E.verdict_rund(_rund(), 4.0)
    assert art == "success"
    for teil in ("T = 4", "gleichverteilter Zufall 4,05 (Formel 4,00)", "ungerundet 4,07", "auf Stufen von 6 gerundet 2,48", "beste gemessene Stufe"):
        assert teil in text, teil
    art, text = E.verdict_rund(_rund(), 0.0)
    assert art == "info" and "keine gemessene Stufe ist besser (beste: Stufen von 6 mit 2,07)" in text and "ungerundet 0,96" in text


def test_verdikt_lastk_warnt_nur_wenn_der_gepaarte_unterschied_ueber_zwei_standardfehlern_liegt():
    z = {"last": 0.9, "zufall_formel": 9.0, "zufall_sim": 9.14, "se_zufall_sim": 0.2, "live": 2.26, "se_live": 0.03,
         "k": {"1": {"w": 4.5, "se": 0.06, "d": -4.6, "se_d": 0.16}, "20": {"w": 10.9, "se": 0.2, "d": 1.8, "se_d": 0.1}}}
    art, text = E.verdict_lastk([{**z, "last": 0.7}, z])
    assert art == "warning"
    for teil in ("Last 90 %", "gleichverteilter Zufall 9,14 (Formel 9,00)", "aktuelle Tafel 2,26", "der letzten 20 Wartezeiten 10,90", "1,80 über dem Zufall"):
        assert teil in text, teil
    z["k"]["20"]["d"] = 0.2                                                   # genau 2 Standardfehler: kein Befund
    assert E.verdict_lastk([z])[0] == "info"


def test_verdikt_verzoegert_nennt_beide_werte():
    v = {"last": 0.8, "zeilen": [{"delta": 4.0, "w_verz": 5.07, "se_verz": 0.02, "w_periodisch": 4.07, "se_periodisch": 0.02}]}
    art, text = E.verdict_verzoegert(v, 4.0)
    assert art == "info" and "laufend verzögert 5,07" in text and "alle T gesetzt 4,07" in text and "Last 80 %" in text


def test_verdikt_zwei_tafeln_je_nach_alter():
    z = {"n": 4, "last": 0.8, "zufall": 4.0, "T": [0.0, 8.0], "d2": [1.34, 3.19], "se_d2": [0.01, 0.01], "alle": [0.96, 7.15], "se_alle": [0.01, 0.04]}
    art, text = E.verdict_zwei(z, 0.0)
    assert art == "warning" and "alle Tafeln sichtbar 0,96, zwei zufällige Tafeln 1,34" in text
    art, text = E.verdict_zwei(z, 8.0)
    assert art == "success" and "alle Tafeln sichtbar 7,15, zwei zufällige Tafeln 3,19" in text and "n" in text
    z["d2"][1] = 7.16
    assert E.verdict_zwei(z, 8.0)[0] == "info"
    assert E.zwei_zeile([z], 4, 0.8) is z and E.zwei_zeile([z], 8, 0.8) is None


# ------------------------------------------------------------------------------------------------------------------------------ Einzellauf

def test_verdikt_live_vergleicht_mit_der_besten_festen_aufteilung():
    s = E.Settings()
    r = {"w": 2.76, "se": 0.05, "refs": {"gleich": 2.33, "raten": 2.33, "best": 2.33}}
    art, text = E.verdict_live(s, r)
    assert art == "warning" and "Tafel 2,76 (Standardfehler 0,05)" in text and "gleichverteilter Zufall 2,33" in text and "schlechter als die beste feste Aufteilung" in text
    assert E.verdict_live(s, {**r, "w": 1.0})[0] == "success"
    art, text = E.verdict_live(s, {**r, "w": 2.40})
    assert art == "info" and "im Messfehler" in text
    assert "gleichverteilter Zufall instabil" in E.verdict_live(s, {**r, "refs": {**r["refs"], "gleich": None}})[1]
