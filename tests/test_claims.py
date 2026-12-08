"""Aussagen: jede Zahl der README wird aus den gefrorenen Messreihen und den Auswertungsfunktionen der App neu gebildet und muss in der README stehen.
Dazu: der Annahmen-Absatz der README gleich dem der App, verbotene Formulierungen (Plan, Abschnitt „Nicht schreiben“) kommen nirgends vor."""

import re
from pathlib import Path

import pytest

import anz_core as K
import anz_daten as D
import anz_evaluation as E
import anz_hand as H
import anz_texts as T

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
Z = E.zahl


def _steht(*teile: str) -> None:
    for t in teile:
        assert t in README, f"nicht in der README: {t!r}"


# ---------------------------------------------------------------- Reiter 1

def test_schwelle_n4_last70():
    z = D.schwelle_zelle(4, 0.7)
    w = dict(zip(z["T"], z["w"]))
    s = E.schwelle(z["T"], z["w"], z["zufall"])
    assert (s["lo"], s["hi"]) == (3.0, 4.0)
    _steht(f"aktuelle Tafel {Z(w[0.0])}", f"bei T = 2 {Z(w[2.0])}", f"bei T = 4 {Z(w[4.0])}", f"gleichverteilter Zufall {Z(z['zufall'])}", f"ab T ≈ {Z(s['tstar'], 1)}")


def test_schwelle_tabelle_n_mal_last():
    for n in (2, 4, 8):
        teile = [Z(E.schwelle(D.schwelle_zelle(n, last)["T"], D.schwelle_zelle(n, last)["w"], D.schwelle_zelle(n, last)["zufall"])["tstar"], 1) for last in (0.5, 0.7, 0.8, 0.9)]
        _steht(f"n = {n}: " + " / ".join(teile))


def test_exakte_kette_schwellen_und_simulation():
    e2 = D.laden("exakt")
    exakt = [s["tstar"] for s in e2["schwellen"]]
    sim = [E.schwelle(D.schwelle_zelle(2, last)["T"], D.schwelle_zelle(2, last)["w"], D.schwelle_zelle(2, last)["zufall"])["tstar"] for last in (0.5, 0.7)]
    _steht(f"T\\* = {Z(exakt[0])} (Last 50 %) und {Z(exakt[1])} (Last 70 %), Simulation {Z(sim[0])} und {Z(sim[1])}")
    assert max(f["kappung"] for f in e2["faelle"]) <= 3e-8 and max(c["kappung"] for z in e2["anteil"]["zeilen"] for c in z["zellen"]) <= 3e-5
    _steht("höchstens 3·10⁻⁸", "höchstens 3·10⁻⁵")


def test_streuung_zahlen():
    f = D.laden("streuung")["faelle"]
    sd = [x["z_sd"] for x in f]
    rel = [x["rel_mittel_prozent"] for x in f]
    se = [x["rel_se_prozent"] for x in f]
    assert all(r > 0 for r in rel)
    _steht(f"z-Werte {Z(min(sd))} bis {Z(max(sd))}", f"relativ +{Z(min(rel))} bis +{Z(max(rel))} %", f"Standardfehler {Z(min(se))} bis {Z(max(se))} %")
    assert f"{Z(min(sd))} und {Z(max(sd))}" in T.PROBLEME_MARKDOWN and f"+{Z(min(rel))} bis +{Z(max(rel))} %" in T.PROBLEME_MARKDOWN
    assert max(x["z_mittel"] for x in f) == pytest.approx(0.17, abs=0.005) and min(x["z_mittel"] for x in f) == pytest.approx(0.01, abs=0.005)
    assert "zwischen 0,01 und 0,17" in T.PROBLEME_MARKDOWN


# ---------------------------------------------------------------- Reiter 2

def test_anteil_zahlen():
    e3 = D.laden("anteil")
    i = {a: k for k, a in enumerate(e3["a"])}
    j = {t: k for k, t in enumerate(e3["T"])}
    zufall = e3["w"][i[0.0]][j[8.0]]
    _steht(f"alle folgen {Z(e3['w'][i[1.0]][j[8.0]])}", f"von 20 % {Z(e3['w'][i[0.2]][j[8.0]])}", f"gleichverteilter Zufall {Z(zufall)}")
    g = {x["T"]: x for x in e3["gepaart"]}
    assert [round(100 * g[t]["astar"]) for t in (2.0, 4.0, 8.0, 16.0)] == [50, 30, 20, 10]
    _steht("(a\\* etwa 50 / 30 / 20 / 10 %; flaches Optimum")
    for t in (2.0, 4.0, 8.0, 16.0):
        assert g[t]["d_astar"] < -E.C.BAND_FAKTOR * g[t]["se_d_astar"], t          # mit a* besser als Zufall
    assert g[2.0]["d_eins"] < -E.C.BAND_FAKTOR * g[2.0]["se_d_eins"]
    assert g[4.0]["d_eins"] > -E.C.BAND_FAKTOR * g[4.0]["se_d_eins"]               # a = 100 % ab T = 4 nicht besser
    assert g[8.0]["d_eins"] > 0 and g[16.0]["d_eins"] > 0
    live_eins, live_viertel = e3["w"][i[1.0]][j[0.0]], e3["w"][i[0.25]][j[0.0]]
    assert live_eins < live_viertel
    _steht(f"({Z(live_eins)} gegen {Z(live_viertel)} bei 25 %)")


# ---------------------------------------------------------------- Reiter 3

def test_gestaltung_zahlen():
    e4 = D.laden("gestaltung")
    zelle = {(z["q"], z["T"]): z for z in e4["rund"]["zellen"]}
    _steht(f"ungerundet {Z(zelle[(0.0, 4.0)]['w'])}", f"auf Stufen von 6 gerundet {Z(zelle[(6.0, 4.0)]['w'])}", f"gleichverteilter Zufall {Z(e4['rund']['zufall_sim'])} (Simulation)")
    _steht(f"({Z(zelle[(0.0, 0.0)]['w'])} ungerundet, {Z(zelle[(8.0, 0.0)]['w'])} bei Stufen von 8)")
    assert all(zelle[(q, 0.0)]["w"] > zelle[(0.0, 0.0)]["w"] for q in (2.0, 3.0, 4.0, 6.0, 8.0, 12.0))      # live: jede Rundung schlechter
    z4 = next(z for z in e4["verzoegert"]["zeilen"] if z["delta"] == 4.0)
    _steht(f"laufend verzögert {Z(z4['w_verz'])}, alle T gesetzt {Z(z4['w_periodisch'])}")


def test_lastk_zahlen():
    lastk = {z["last"]: z for z in D.laden("gestaltung")["lastk"]}
    k90, k70 = lastk[0.9], lastk[0.7]
    _steht(f"Last 90 %: k = 1 {Z(k90['k']['1']['w'])}, k = 5 {Z(k90['k']['5']['w'])}, k = 20 {Z(k90['k']['20']['w'])} gegen gleichverteilten Zufall {Z(k90['zufall_formel'])} (Formel)",
           f"Last 70 %: {Z(k70['k']['1']['w'])} / {Z(k70['k']['5']['w'])} / {Z(k70['k']['20']['w'])} gegen {Z(k70['zufall_formel'])}", f"k = 20, Last 90 %: {Z(k90['k']['20']['se'])}")
    assert k90["k"]["20"]["d"] > E.C.BAND_FAKTOR * k90["k"]["20"]["se_d"]


def test_zwei_tafeln_zahlen():
    zw = D.laden("gestaltung")["zwei"]
    z = E.zwei_zeile(zw, 4, 0.8)
    i, j = z["T"].index(8.0), z["T"].index(0.0)
    _steht(f"bei T = 8 {Z(z['d2'][i])} gegen {Z(z['alle'][i])} mit allen Tafeln", f"bei aktueller Tafel schlechter ({Z(z['d2'][j])} gegen {Z(z['alle'][j])})")
    assert z["d2"][j] > z["alle"][j] and z["d2"][i] < z["alle"][i]
    for n in (4, 8):
        s = E.schwelle(E.zwei_zeile(zw, n, 0.8)["T"], E.zwei_zeile(zw, n, 0.8)["d2"], E.zwei_zeile(zw, n, 0.8)["zufall"])
        assert (s["lo"], s["hi"]) == (8.0, 16.0)
        assert E.schwelle(E.zwei_zeile(zw, n, 0.9)["T"], E.zwei_zeile(zw, n, 0.9)["d2"], E.zwei_zeile(zw, n, 0.9)["zufall"])["art"] == "kein"
    _steht("zwischen T = 8 und 16", "Last 90 %: bis T = 16 besser als Zufall")


# ---------------------------------------------------------------- Zufallsraster und ungleiche Raten

def test_raster_zahlen():
    e5 = D.laden("raster")
    b = E.auszaehlung_raster(e5, 4.0, "best")
    g = E.auszaehlung_raster(e5, 4.0, "gleich")
    _steht(f"in {b['schlechter']} von {b['n']} schlechter als die beste feste Aufteilung", f"in {g['schlechter']} von {g['n']} schlechter als gleichverteilter Zufall")
    s0, s75 = E.auszaehlung_nach_sigma(e5, 4.0, 0.0), E.auszaehlung_nach_sigma(e5, 4.0, 0.75)
    _steht(f"bei σ = 0 waren es {s0['schlechter']} von {s0['n']}, bei σ = 0,75 {s75['schlechter']} von {s75['n']}")
    _steht("hängt an der Mischung der Instanzen")


def test_stabilitaet_zahlen():
    e5 = D.laden("raster")
    inst, alle = E.instabil_anteil(e5)
    st = e5["stabilitaet"]
    namen = {"0.25": "0,25", "0.5": "0,5", "0.75": "0,75"}
    teile = [f"σ = {namen[s]}: {E.ganz(st[s]['instabil'])} von {E.ganz(st[s]['instanzen'])}" for s in namen]
    _steht(f"Instabil in {E.ganz(inst)} von {E.ganz(alle)} Instanzen", *teile)
    assert st["0.0"]["instabil"] == 0
    _steht("σ = 0: 0,")


def test_ungleiche_raten_zahlen():
    z = {x["last"]: x for x in D.laden("raster")["ungleich"]}
    s = {last: E.schwelle_ungleich(z[last])["tstar"] for last in z}
    assert z[0.7]["w_gleich"] is None
    _steht(f"Zufall nach Raten {Z(z[0.7]['w_raten'])}, beste feste Aufteilung {Z(z[0.7]['w_best'])}", f"ab T ≈ {Z(s[0.7], 1)} schlechter", f"Last 60 %: ab T ≈ {Z(s[0.6], 1)}", f"Last 80 %: ab T ≈ {Z(s[0.8], 1)}")


# ---------------------------------------------------------------- Absätze, Handbeispiele

def test_virtuelle_schlange_zahlen():
    faktoren = [K.cobham(0.9, r)["faktor_normal"] for r in (0.1, 0.2, 0.3, 0.5)]
    _steht("das 1,10- / 1,22- / 1,37- / 1,82-fache")
    assert [Z(f) for f in faktoren] == ["1,10", "1,22", "1,37", "1,82"]
    assert abs(K.cobham(0.9, 0.3)["mittel"] - 9.0) < 1e-12
    fg = K.freihaltung_gitter()
    assert (fg["kombinationen"], fg["stabil"], fg["beide_besser"], fg["mittel_besser"]) == (1330, 377, 0, 0)
    _steht("1.330 Kombinationen, von denen 377 stabil waren", "das Mittel über alle bleibt 9,00")


def test_handbeispiele_in_der_readme():
    b = H.beispiele()
    assert (b["B Herd, live"], b["B Herd, Zufall"], b["B Herd, veraltet"]) == (4, 5, 6)
    _steht("aktuelle Tafel 4, Zufall 5, eingefrorene Tafel 6")


# ---------------------------------------------------------------- Texte

def test_annahmen_absatz_der_readme_gleich_dem_der_app():
    m = re.search(r"<!-- ANNAHMEN-ANFANG -->(.*?)<!-- ANNAHMEN-ENDE -->", README, flags=re.S)
    assert m and m.group(1).strip() == T.ASSUMPTIONS_MARKDOWN.strip()


VERBOTEN = ("Anzeigen im Park sind veraltet", "Disney", "immer besser", "typisch für Freizeitparks", "52 %", "81 %", "0,1 bis 0,3 %", "Schwanz", "Saatwert", "Saat ")
VERBOTENE_WOERTER = re.compile(r"(trägt|tragen|tragend)")


@pytest.mark.parametrize("datei", ["README.md", "app.py", "anz_texts.py", "anz_evaluation.py", "anz_constants.py"])
def test_verbotene_formulierungen_kommen_nicht_vor(datei):
    text = (ROOT / datei).read_text(encoding="utf-8")
    for v in VERBOTEN:
        assert v not in text, (datei, v)
    assert "TODO" not in text
    assert not VERBOTENE_WOERTER.search(text), (datei, VERBOTENE_WOERTER.search(text).group(0))


def test_readme_nennt_die_nachbarn_und_die_offene_heimat():
    for nachbar in ("power-of-d-demo", "nash-demo", "sitzplatz-demo", "schlangenwahl-demo", "schlangenwahl-spieler-demo", "bunching-demo", "meldeverzug-demo", "priority-queue-demo"):
        assert nachbar in README
    _steht("Heimat der Demo", "ist offen", "Anwendungsbeispiel, keine Beratung")
