"""Gefrorene Messreihen (data/*.json): Struktur der Dateien und Nachrechnen einzelner Zellen mit dem Generator `tools/messreihe.py`.

Das vollständige Nachrechnen aller Zellen dauert etwa eine Viertelstunde und läuft als `tools/messreihe.py --check`; hier wird je Abschnitt eine Zelle neu gerechnet (im Band,
die Exponentialzahlen laufen über np.log und können sich in der letzten Binärstelle unterscheiden)."""

import importlib.util
import math
from pathlib import Path

import pytest

import anz_constants as C
import anz_core as K
import anz_daten as D

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("anz_messreihe_generator", ROOT / "tools" / "messreihe.py")
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

REL = 1e-4


def _gleich(a: float, b: float) -> bool:
    return abs(a - b) <= REL * max(abs(a), abs(b)) + 1e-9


# ---------------------------------------------------------------- Struktur

def test_jede_datei_aus_den_konstanten_existiert_und_hat_eine_beschreibung():
    for name in C.DATEN:
        d = D.laden(name)
        assert d["meta"]["beschreibung"], name


def test_schwelle_gitter_laenge_und_monotonie():
    e1 = D.laden("schwelle")
    assert len(e1["zellen"]) == len(C.N_WAHL) * len(C.LAST_WAHL)
    for z in e1["zellen"]:
        assert z["T"] == list(C.T_WAHL)
        assert len(z["w"]) == len(z["se"]) == len(C.T_WAHL)
        assert all(s > 0 for s in z["se"])
        assert abs(z["zufall"] - z["last"] / (1 - z["last"])) < 1e-5
        # gleiche Raten: eine ältere Tafel ist im Band nie besser als eine jüngere
        for i in range(len(z["T"]) - 1):
            assert z["w"][i + 1] > z["w"][i] - C.BAND_FAKTOR * math.hypot(z["se"][i], z["se"][i + 1]), (z["n"], z["last"], z["T"][i])


def test_exakt_kappungsmasse_klein_und_werte_positiv():
    e2 = D.laden("exakt")
    assert len(e2["faelle"]) == 9
    for z in e2["faelle"]:
        assert z["w"] > 0 and z["kappung"] < 1e-7
    zellen = [c for z in e2["anteil"]["zeilen"] for c in z["zellen"]]
    assert len(zellen) == 20
    for z in zellen:
        assert z["w"] > 0 and z["kappung"] < 1e-4      # der größte Wert: a = 1, T = 16 (2,7·10⁻⁵)
    for s in e2["schwellen"]:
        assert s["tstar"] is not None and s["gitter"][0] < s["tstar"] < s["gitter"][-1]


def test_anteil_tabelle_ohne_nullspalten_und_a0_ist_zufall():
    e3 = D.laden("anteil")
    assert e3["a"] == [0.0] + list(C.A_WAHL)
    assert len(e3["w"]) == len(e3["se"]) == len(e3["a"])
    zeile0 = e3["w"][0]
    assert max(zeile0) - min(zeile0) < 1e-9, "a = 0 ist der gleichverteilte Zufall, unabhängig von T"
    for j, T in enumerate(e3["T"][1:], start=1):
        spalte = [w[j] for w in e3["w"]]
        assert len(set(spalte)) > 1, f"Spalte T = {T} ist konstant: die Tafel hätte keine Wirkung"
    for g in e3["gepaart"]:
        assert g["astar"] in C.A_WAHL and g["se_astar"] > 0 and g["se_d_astar"] > 0


def test_gestaltung_jede_form_weicht_von_ihren_nachbarn_ab():
    e4 = D.laden("gestaltung")
    rund = e4["rund"]["zellen"]
    assert {z["q"] for z in rund} == {0.0, *C.Q_WAHL}
    for T in (2.0, 4.0, 8.0):
        spalte = [z["w"] for z in sorted((z for z in rund if z["T"] == T), key=lambda z: z["q"])]
        assert len(set(spalte)) == len(spalte), f"Spalte T = {T}: zwei Stufenbreiten mit gleichem Wert"
    for z in e4["verzoegert"]["zeilen"]:
        assert z["w_verz"] != z["w_periodisch"]
    for z in e4["lastk"]:
        ws = [z["k"][str(k)]["w"] for k in C.K_WAHL]
        assert len(set(ws)) == len(ws)
    for z in e4["zwei"]:
        assert z["d2"] != z["alle"]
        assert all(a != b for a, b in zip(z["d2"][1:], z["alle"][1:]))


def test_raster_instanzen_stammen_aus_dem_erzeuger():
    e5 = D.laden("raster")
    assert len(e5["instanzen"]) == e5["meta"]["instanzen"] == M.RASTER_N
    for i, x in enumerate(e5["instanzen"]):
        y = M.instanz(i, e5["meta"]["instanz_seed"])
        assert (x["n"], x["sigma"], x["mu"], x["rho"]) == (y["n"], y["sigma"], y["mu"], y["rho"])
        assert x["T"] == [0.0, 2.0, 4.0, 8.0] and all(s > 0 for s in x["se"])
        assert x["w_best"] <= x["w_raten"] + 1e-6
        assert x["w_gleich"] is None or x["w_best"] <= x["w_gleich"] + 1e-6
    st = e5["stabilitaet"]
    assert sum(v["instanzen"] for v in st.values()) == e5["meta"]["stabilitaet_instanzen"]
    assert st["0.0"]["instabil"] == 0, "gleiche Raten: der gleichverteilte Zufall ist bei Last unter 1 stabil"
    assert st["0.25"]["instabil"] / st["0.25"]["instanzen"] < st["0.5"]["instabil"] / st["0.5"]["instanzen"] < st["0.75"]["instabil"] / st["0.75"]["instanzen"]
    for z in e5["ungleich"]:
        assert z["w_gleich"] is None, "bei den Raten 1,6; 1,2; 0,8; 0,4 ist der gleichverteilte Zufall bis Last 80 % instabil"
        assert abs(sum(z["p_best"]) - 1) < 1e-4


def test_streuung_vier_faelle_ohne_hinweis_auf_zu_kleine_standardfehler():
    e6 = D.laden("streuung")
    assert len(e6["faelle"]) == 4 and e6["meta"]["gruppen"] == 24
    for z in e6["faelle"]:
        assert 0.7 < z["z_sd"] < 1.3
        assert abs(z["z_mittel"]) < 0.5


# ---------------------------------------------------------------- einzelne Zellen neu gerechnet

def test_schwelle_zelle_n2_last05_t2_nachgerechnet():
    z = D.schwelle_zelle(2, 0.5)
    i = z["T"].index(2.0)
    _, m, se = M.zelle((1.0, 1.0), 1.0, K.regel_aus_form("fein", 2.0), M.SCHWELLE_R, M.SCHWELLE_NC, 41002)
    assert _gleich(m, z["w"][i]) and _gleich(se, z["se"][i])


def test_anteil_a02_t8_nachgerechnet():
    e3 = D.laden("anteil")
    i, j = e3["a"].index(0.2), e3["T"].index(8.0)
    _, m, se = M.zelle((1.0,) * 4, 3.2, K.regel_aus_form("fein", 8.0, 0.2), M.ANTEIL_R, M.ANTEIL_NC, M.ANTEIL_SEED_B)
    assert _gleich(m, e3["w"][i][j]) and _gleich(se, e3["se"][i][j])


def test_gestaltung_q6_t4_und_k20_nachgerechnet():
    e4 = D.laden("gestaltung")
    z = next(c for c in e4["rund"]["zellen"] if c["q"] == 6.0 and c["T"] == 4.0)
    _, m, se = M.zelle((1.0,) * 4, 3.2, K.regel_aus_form("q6", 4.0), M.GESTALT_R, M.GESTALT_NC, 81000)
    assert _gleich(m, z["w"]) and _gleich(se, z["se"])
    k20 = next(x for x in e4["lastk"] if x["last"] == 0.7)["k"]["20"]
    _, m2, _ = M.zelle((1.0,) * 4, 2.8, K.Regel("lastk", k=20), M.GESTALT_R, M.GESTALT_NC, 81000)
    assert _gleich(m2, k20["w"])


def test_raster_instanz0_t4_nachgerechnet():
    e5 = D.laden("raster")
    x = e5["instanzen"][0]
    lam = x["rho"] * sum(x["mu"])
    _, m, se = M.zelle(x["mu"], lam, K.regel_aus_form("fein", 4.0), M.RASTER_R, M.RASTER_NC, 500000, M.RASTER_EINSCHWING)
    i = x["T"].index(4.0)
    assert _gleich(m, x["w"][i]) and _gleich(se, x["se"][i])
    p, w_best = K.best_split(lam, x["mu"])
    assert _gleich(w_best, x["w_best"])


@pytest.mark.parametrize("index", [0, 4])
def test_exakte_faelle_nachgerechnet(index):
    z = D.laden("exakt")["faelle"][index]
    w, kap = K.exakt_n2(tuple(z["mu"]), z["lam"], z["T"], z["a"], C.EXAKT_K)
    assert _gleich(w, z["w"]) and kap < 1e-7


def test_streuung_erster_fall_nachgerechnet():
    f = D.laden("streuung")["faelle"][0]
    ex, _ = K.exakt_n2((1.0, 1.0), f["lam"], f["T"], f["a"], C.EXAKT_K)
    assert _gleich(ex, f["exakt"])
    zs = []
    for g in range(M.STREU_GRUPPEN):
        w = K.laeufe((1.0, 1.0), f["lam"], K.regel_aus_form("fein", f["T"], f["a"]), M.STREU_R, M.STREU_NC, M.STREU_EINSCHWING, M.STREU_SEED + 100 * g)
        m, se = K.mittel_se(w)
        zs.append((m - ex) / se)
    mittel = sum(zs) / len(zs)
    sd = math.sqrt(sum((z - mittel) ** 2 for z in zs) / (len(zs) - 1))
    assert abs(mittel - f["z_mittel"]) < 1e-2 and abs(sd - f["z_sd"]) < 1e-2
