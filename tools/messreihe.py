"""Gefrorene Messreihen der Demo: erzeugt die JSON-Dateien in data/ und rechnet sie mit --check nach.

Aufruf (Test-venv, im Demo-Ordner):  python tools/messreihe.py [--only schwelle|exakt|anteil|gestaltung|raster|streuung] [--check]
  ohne --check:  rechnet neu und schreibt data/<Datei>.json
  mit --check:   rechnet neu und vergleicht mit der gespeicherten Datei (Band: relative Toleranz 1e-4, siehe `vergleich`); schreibt nichts

Die App liest nur die JSON-Dateien. Alle Zahlen sind Modellannahmen. Zufall: SplitMix64 (anz_rng.py, anz_core.py); die Gleichverteilten sind auf jeder
Plattform bitgleich, die Exponentialzahlen laufen über np.log (letzte Binärstelle plattformabhängig), darum prüft --check als Band.
Laufzeit (ein Kern): schwelle rund 5 Minuten, anteil 4, gestaltung 5, raster 6, exakt 2."""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

HIER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HIER))

import anz_constants as C  # noqa: E402
import anz_core as K  # noqa: E402
from anz_rng import SplitMix64  # noqa: E402

DATA = HIER / "data"
REL_TOL = 1e-4

# Läufe, Besucher je Lauf und Zufalls-Seeds (jede Zelle: R Läufe zu je NC Besuchern, die ersten EINSCHWING zählen nicht)
SCHWELLE_R, SCHWELLE_NC = 12, 100000
ANTEIL_R, ANTEIL_NC, ANTEIL_SEED_B = 12, 100000, 71000
ANTEIL_AUSWAHL_R, ANTEIL_AUSWAHL_NC, ANTEIL_SEED_A = 6, 60000, 61000
GESTALT_R, GESTALT_NC = 12, 100000
RASTER_N, RASTER_R, RASTER_NC, RASTER_EINSCHWING = 120, 6, 40000, 4000
RASTER_STABILITAET_N = 100000
UNGLEICH_MU = (1.6, 1.2, 0.8, 0.4)

T0 = time.time()


def log(s: str) -> None:
    print(f"[{time.time() - T0:5.0f} s] {s}", flush=True)


def r6(x: float) -> float:
    return round(float(x), 6)


def zelle(mu, lam, regel, R, nc, seed0, warm=C.EINSCHWING):
    w = K.laeufe(mu, lam, regel, R, nc, warm, seed0)
    m, se = K.mittel_se(w)
    return w, r6(m), r6(se)


# ---------------------------------------------------------------- Reiter 1: Schwelle T* (gleiche Raten, alle folgen, ungerundet)

def rechne_schwelle() -> dict:
    zellen = []
    for n in C.N_WAHL:
        for last in C.LAST_WAHL:
            lam = last * n
            ws, ses = [], []
            for T in C.T_WAHL:
                nc = SCHWELLE_NC if n <= 4 else 80000
                _, m, se = zelle((1.0,) * n, lam, K.regel_aus_form("fein", T), SCHWELLE_R, nc, 41000 + n)
                ws.append(m)
                ses.append(se)
            zellen.append({"n": n, "last": last, "zufall": r6(last / (1 - last)), "T": list(C.T_WAHL), "w": ws, "se": ses})
            log(f"schwelle n={n} Last {last}: {ws[0]} .. {ws[-1]}")
    return {"meta": {"beschreibung": "mittlere Wartezeit bis Einstieg, gleiche Raten, alle Besucher folgen der Tafel (a = 1), Tafel ungerundet", "laeufe": SCHWELLE_R,
                     "besucher_je_lauf": SCHWELLE_NC, "besucher_n8": 80000, "einschwing": C.EINSCHWING, "seed0": "41000 + n"}, "zellen": zellen}


# ---------------------------------------------------------------- exakte Kette für n = 2

EXAKT_FAELLE = [((1.0, 1.0), 1.0, 0.0, 1.0), ((1.0, 1.0), 1.6, 0.0, 1.0), ((1.5, 0.5), 1.4, 0.0, 1.0), ((1.0, 1.0), 1.0, 0.5, 1.0), ((1.0, 1.0), 1.0, 2.0, 1.0),
                ((1.0, 1.0), 1.6, 1.0, 1.0), ((1.0, 1.0), 1.6, 3.0, 1.0), ((1.5, 0.5), 1.4, 1.0, 1.0), ((1.0, 1.0), 1.6, 2.0, 0.5)]


def rechne_exakt() -> dict:
    faelle = []
    for mu, lam, T, a in EXAKT_FAELLE:
        w, kap = K.exakt_n2(mu, lam, T, a, C.EXAKT_K)
        faelle.append({"mu": list(mu), "lam": lam, "T": T, "a": a, "w": r6(w), "kappung": float(f"{kap:.3g}")})
    log("exakt: Fälle")
    schwellen = []
    for last in (0.5, 0.7):
        lam = 2 * last
        wz = last / (1 - last)
        gitter = [1.0, 2.0, 4.0, 6.0, 8.0, 12.0]
        diffs = [K.exakt_n2((1.0, 1.0), lam, T, 1.0, C.EXAKT_K)[0] - wz for T in gitter]
        tstar = None
        for i in range(len(gitter) - 1):
            if diffs[i] < 0 <= diffs[i + 1]:
                tstar = brentq(lambda T: K.exakt_n2((1.0, 1.0), lam, T, 1.0, C.EXAKT_K)[0] - wz, gitter[i], gitter[i + 1], xtol=1e-4)
                break
        schwellen.append({"last": last, "zufall": r6(wz), "gitter": gitter, "differenz": [r6(d) for d in diffs], "tstar": r6(tstar) if tstar is not None else None})
        log(f"exakt: T* bei Last {last}: {tstar}")
    tabelle = []
    for a in (0.25, 0.5, 0.75, 1.0):
        zeile = []
        for T in (0.0, 2.0, 4.0, 8.0, 16.0):
            w, kap = K.exakt_n2((1.0, 1.0), 1.6, T, a, C.EXAKT_K)
            zeile.append({"T": T, "w": r6(w), "kappung": float(f"{kap:.3g}")})
        tabelle.append({"a": a, "zellen": zeile})
    log("exakt: Anteil")
    return {"meta": {"beschreibung": "exakte Kette n = 2 (Uniformisierung), gekappt bei K", "K": C.EXAKT_K}, "faelle": faelle, "schwellen": schwellen,
            "anteil": {"last": 0.8, "zufall": 4.0, "zeilen": tabelle}}


# ---------------------------------------------------------------- Reiter 2: Anteil a

def rechne_anteil() -> dict:
    n, last = 4, 0.8
    lam = last * n
    mu = (1.0,) * n
    ts_aus = (2.0, 4.0, 8.0, 16.0)
    # Auswahl auf den Zufalls-Seeds A: bestes a je T
    astar = {}
    auswahl = {}
    for T in ts_aus:
        werte = []
        for a in C.A_WAHL:
            w, m, _ = zelle(mu, lam, K.regel_aus_form("fein", T, a), ANTEIL_AUSWAHL_R, ANTEIL_AUSWAHL_NC, ANTEIL_SEED_A)
            werte.append(m)
        auswahl[str(T)] = werte
        astar[str(T)] = C.A_WAHL[int(np.argmin(werte))]
        log(f"anteil Auswahl T={T}: a* = {astar[str(T)]}")
    # Bewertung auf den getrennten Zufalls-Seeds B
    tabelle = {}
    laeufe = {}
    for a in (0.0,) + C.A_WAHL:
        for T in (0.0, 2.0, 4.0, 8.0, 16.0):
            w, m, se = zelle(mu, lam, K.regel_aus_form("fein", T, a), ANTEIL_R, ANTEIL_NC, ANTEIL_SEED_B)
            tabelle[(a, T)] = (m, se)
            laeufe[(a, T)] = w
        log(f"anteil Tabelle a = {a}")
    gepaart = []
    for T in ts_aus:
        a_s = astar[str(T)]
        d_star = laeufe[(a_s, T)] - laeufe[(0.0, T)]
        d_eins = laeufe[(1.0, T)] - laeufe[(0.0, T)]
        ms, ses = K.mittel_se(d_star)
        m1, se1 = K.mittel_se(d_eins)
        gepaart.append({"T": T, "astar": a_s, "w_astar": tabelle[(a_s, T)][0], "se_astar": tabelle[(a_s, T)][1], "w_eins": tabelle[(1.0, T)][0], "se_eins": tabelle[(1.0, T)][1],
                        "w_zufall": tabelle[(0.0, T)][0], "d_astar": r6(ms), "se_d_astar": r6(ses), "d_eins": r6(m1), "se_d_eins": r6(se1)})
    return {"meta": {"beschreibung": "Anteil a der Besucher folgt der Tafel, n = 4 gleiche Fahrgeschäfte, Last 0,8; a = 0 ist die gleichverteilte Zufallswahl",
                     "n": n, "last": last, "laeufe": ANTEIL_R, "besucher_je_lauf": ANTEIL_NC, "seed_bewertung": ANTEIL_SEED_B, "seed_auswahl": ANTEIL_SEED_A,
                     "auswahl_laeufe": ANTEIL_AUSWAHL_R, "auswahl_besucher": ANTEIL_AUSWAHL_NC, "a_raster": list(C.A_WAHL)},
            "T": [0.0, 2.0, 4.0, 8.0, 16.0], "a": [0.0] + list(C.A_WAHL),
            "w": [[tabelle[(a, T)][0] for T in (0.0, 2.0, 4.0, 8.0, 16.0)] for a in (0.0,) + C.A_WAHL],
            "se": [[tabelle[(a, T)][1] for T in (0.0, 2.0, 4.0, 8.0, 16.0)] for a in (0.0,) + C.A_WAHL],
            "auswahl": {"T": list(ts_aus), "w": [auswahl[str(T)] for T in ts_aus]}, "gepaart": gepaart}


# ---------------------------------------------------------------- Reiter 3: Gestaltung

def rechne_gestaltung() -> dict:
    n = 4
    mu = (1.0,) * n
    out = {"meta": {"beschreibung": "Gestaltung der Tafel (n = 4 gleiche Fahrgeschäfte, alle folgen, a = 1) und zwei zufällige Tafeln (n = 4 und 8)", "laeufe": GESTALT_R,
                    "besucher_je_lauf": GESTALT_NC, "seed0_n4": 81000, "seed0_zwei": "91000 + n"}}
    # (a) gerundet und verzögert, Last 0,8; Zufall mit denselben Zufalls-Seeds
    lam = 3.2
    w0, m0, se0 = zelle(mu, lam, K.Regel(a=0.0), GESTALT_R, GESTALT_NC, 81000)
    zeilen = {}
    for q in (0.0,) + C.Q_WAHL:
        for T in (0.0, 2.0, 4.0, 8.0):
            regel = K.regel_aus_form("fein" if q == 0 else f"q{int(q)}", T)
            w, m, se = zelle(mu, lam, regel, GESTALT_R, GESTALT_NC, 81000)
            dm, dse = K.mittel_se(w - w0)
            zeilen[f"{int(q)}|{T:g}"] = {"q": q, "T": T, "w": m, "se": se, "d": r6(dm), "se_d": r6(dse)}
        log(f"gestaltung q = {q}")
    out["rund"] = {"last": 0.8, "zufall_formel": 4.0, "zufall_sim": m0, "se_zufall_sim": se0, "zellen": list(zeilen.values())}
    verz = []
    for dl in (1.0, 2.0, 4.0, 8.0):
        wv, mv, sev = zelle(mu, lam, K.Regel("verzoegert", delta=dl), GESTALT_R, GESTALT_NC, 81000)
        wp, mp, sep = zelle(mu, lam, K.regel_aus_form("fein", dl), GESTALT_R, GESTALT_NC, 81000)
        verz.append({"delta": dl, "w_verz": mv, "se_verz": sev, "w_periodisch": mp, "se_periodisch": sep})
    out["verzoegert"] = {"last": 0.8, "zeilen": verz}
    # (b) Mittel der letzten k Wartezeiten
    lastk = []
    for last in (0.7, 0.9):
        lam_k = last * n
        wz_l, mz, sez = zelle(mu, lam_k, K.Regel(a=0.0), GESTALT_R, GESTALT_NC, 81000)
        _, ml, sel = zelle(mu, lam_k, K.Regel("live"), GESTALT_R, GESTALT_NC, 81000)
        zeile = {"last": last, "zufall_formel": r6(last / (1 - last)), "zufall_sim": mz, "se_zufall_sim": sez, "live": ml, "se_live": sel, "k": {}}
        for kk in C.K_WAHL:
            w, m, se = zelle(mu, lam_k, K.Regel("lastk", k=kk), GESTALT_R, GESTALT_NC, 81000)
            dm, dse = K.mittel_se(w - wz_l)
            zeile["k"][str(kk)] = {"w": m, "se": se, "d": r6(dm), "se_d": r6(dse)}
        lastk.append(zeile)
        log(f"gestaltung lastk Last {last}")
    out["lastk"] = lastk
    # (c) zwei zufällige Tafeln gegen alle
    zwei = []
    for nn in (4, 8):
        for last in (0.8, 0.9):
            lam_z = last * nn
            muz = (1.0,) * nn
            zeile = {"n": nn, "last": last, "zufall": r6(last / (1 - last)), "T": [0.0, 2.0, 4.0, 8.0, 16.0], "d2": [], "se_d2": [], "alle": [], "se_alle": []}
            for T in zeile["T"]:
                _, m2, s2 = zelle(muz, lam_z, K.regel_aus_form("d2", T), GESTALT_R, GESTALT_NC, 91000 + nn)
                _, ma, sa = zelle(muz, lam_z, K.regel_aus_form("fein", T), GESTALT_R, GESTALT_NC, 91000 + nn)
                zeile["d2"].append(m2)
                zeile["se_d2"].append(s2)
                zeile["alle"].append(ma)
                zeile["se_alle"].append(sa)
            zwei.append(zeile)
            log(f"gestaltung zwei Tafeln n={nn} Last {last}")
    out["zwei"] = zwei
    return out


# ---------------------------------------------------------------- Reiter 1: Zufallsraster und ungleiche Raten

def instanz(i: int, basis: int) -> dict:
    """Instanz i: n in 2..6, Streuung sigma der Raten, Raten exp(sigma * z) auf Mittel 1 normiert, Last rho ~ U(0,4; 0,95); alles aus SplitMix64(basis + i)."""
    rng = SplitMix64(basis + i)
    n = 2 + rng.below(5)
    sigma = (0.0, 0.25, 0.5, 0.75)[rng.below(4)]
    mu = [round(math.exp(sigma * rng.normal()), 6) for _ in range(n)]
    mean = sum(mu) / n
    mu = [round(x / mean, 6) for x in mu]
    rho = round(0.4 + 0.55 * rng.random(), 4)
    return {"n": n, "sigma": sigma, "mu": mu, "rho": rho}


def rechne_raster() -> dict:
    # (a) Anteil der Instanzen, in denen die gleichverteilte Zufallswahl instabil ist (nur Formel)
    inst_n = {s: 0 for s in (0.0, 0.25, 0.5, 0.75)}
    inst_u = {s: 0 for s in (0.0, 0.25, 0.5, 0.75)}
    for i in range(RASTER_STABILITAET_N):
        x = instanz(i, 900000)
        lam = x["rho"] * sum(x["mu"])
        inst_n[x["sigma"]] += 1
        if lam / x["n"] >= min(x["mu"]):
            inst_u[x["sigma"]] += 1
    log("raster: Stabilität")
    # (b) Instanzen mit Simulation
    Ts = (0.0, 2.0, 4.0, 8.0)
    zeilen = []
    for i in range(RASTER_N):
        x = instanz(i, 777000)
        mu = x["mu"]
        lam = x["rho"] * sum(mu)
        n = x["n"]
        w_g = K.split_wait(K.uniform_split(n), lam, mu)
        w_r = K.split_wait(K.prop_split(mu), lam, mu)
        _, w_b = K.best_split(lam, mu)
        ws, ses = [], []
        for T in Ts:
            _, m, se = zelle(mu, lam, K.regel_aus_form("fein", T), RASTER_R, RASTER_NC, 500000 + 10 * i, RASTER_EINSCHWING)
            ws.append(m)
            ses.append(se)
        zeilen.append({**x, "w_gleich": None if math.isinf(w_g) else r6(w_g), "w_raten": r6(w_r), "w_best": r6(w_b), "T": list(Ts), "w": ws, "se": ses})
        if i % 20 == 0:
            log(f"raster Instanz {i}")
    # (c) ungleiche Raten, n = 4
    ungleich = []
    for last in (0.6, 0.7, 0.8):
        lam = last * sum(UNGLEICH_MU)
        pb, wb = K.best_split(lam, UNGLEICH_MU)
        wg = K.split_wait(K.uniform_split(4), lam, UNGLEICH_MU)
        zeile = {"last": last, "w_gleich": None if math.isinf(wg) else r6(wg), "w_raten": r6(K.split_wait(K.prop_split(UNGLEICH_MU), lam, UNGLEICH_MU)), "w_best": r6(wb),
                 "p_best": [r6(p) for p in pb], "T": [0.0, 1.0, 2.0, 3.0, 4.0, 8.0], "w": [], "se": []}
        for T in zeile["T"]:
            _, m, se = zelle(UNGLEICH_MU, lam, K.regel_aus_form("fein", T), 12, 100000, 101000)
            zeile["w"].append(m)
            zeile["se"].append(se)
        ungleich.append(zeile)
        log(f"raster ungleich Last {last}")
    return {"meta": {"beschreibung": "Zufallsraster (n = 2 bis 6, Raten exp(sigma z) mit Mittel 1, Last U(0,4; 0,95)) und ungleiche Raten (1,6; 1,2; 0,8; 0,4); alle folgen der Tafel",
                     "instanzen": RASTER_N, "laeufe": RASTER_R, "besucher_je_lauf": RASTER_NC, "einschwing": RASTER_EINSCHWING, "instanz_seed": 777000, "sim_seed0": "500000 + 10 i",
                     "stabilitaet_instanzen": RASTER_STABILITAET_N, "stabilitaet_seed": 900000},
            "stabilitaet": {str(s): {"instanzen": inst_n[s], "instabil": inst_u[s]} for s in inst_n}, "instanzen": zeilen, "ungleich": ungleich}


# ---------------------------------------------------------------- Streuung der Simulation gegen die exakte Kette (n = 2)

STREU_FAELLE = [(1.0, 0.0, 1.0), (1.6, 3.0, 1.0), (1.6, 2.0, 0.5), (1.0, 2.0, 1.0)]       # (λ, T, a), gleiche Raten 1, 1
STREU_GRUPPEN, STREU_R, STREU_NC, STREU_EINSCHWING, STREU_SEED = 24, 6, 25000, 2500, 300000


def rechne_streuung() -> dict:
    faelle = []
    for lam, T, a in STREU_FAELLE:
        ex, _ = K.exakt_n2((1.0, 1.0), lam, T, a, C.EXAKT_K)
        zs, rel = [], []
        for g in range(STREU_GRUPPEN):
            w = K.laeufe((1.0, 1.0), lam, K.regel_aus_form("fein", T, a), STREU_R, STREU_NC, STREU_EINSCHWING, STREU_SEED + 100 * g)
            m, se = K.mittel_se(w)
            zs.append((m - ex) / se)
            rel.append(m / ex - 1)
        zs, rel = np.array(zs), np.array(rel)
        faelle.append({"lam": lam, "T": T, "a": a, "exakt": r6(ex), "z_mittel": r6(zs.mean()), "z_sd": r6(zs.std(ddof=1)), "z_max_betrag": r6(np.abs(zs).max()),
                       "rel_mittel_prozent": r6(100 * rel.mean()), "rel_se_prozent": r6(100 * rel.std(ddof=1) / math.sqrt(len(rel)))})
        log(f"streuung lam={lam} T={T} a={a}: z sd {zs.std(ddof=1):.2f}")
    return {"meta": {"beschreibung": "Mittel der kundenweisen Simulation gegen die exakte Kette (n = 2, gleiche Raten): z = (Mittel - exakt) / Standardfehler je Gruppe",
                     "gruppen": STREU_GRUPPEN, "laeufe": STREU_R, "besucher_je_lauf": STREU_NC, "einschwing": STREU_EINSCHWING, "seed0": f"{STREU_SEED} + 100 g"}, "faelle": faelle}


ABSCHNITTE = {"schwelle": rechne_schwelle, "exakt": rechne_exakt, "anteil": rechne_anteil, "gestaltung": rechne_gestaltung, "raster": rechne_raster, "streuung": rechne_streuung}


# ---------------------------------------------------------------- Vergleich, Ein- und Ausgabe

def vergleich(alt, neu, pfad="") -> list[str]:
    """Liste der Abweichungen: Zahlen im Band (relativ REL_TOL, absolut 1e-9), alles andere exakt."""
    if isinstance(alt, dict) and isinstance(neu, dict):
        fehler = [f"{pfad}: Schlüssel {sorted(set(alt) ^ set(neu))}"] if set(alt) != set(neu) else []
        for k in alt:
            if k in neu:
                fehler += vergleich(alt[k], neu[k], f"{pfad}/{k}")
        return fehler
    if isinstance(alt, list) and isinstance(neu, list):
        if len(alt) != len(neu):
            return [f"{pfad}: Länge {len(alt)} gegen {len(neu)}"]
        return [f for x, y in zip(alt, neu) for f in vergleich(x, y, pfad + "[]")]
    if isinstance(alt, (int, float)) and isinstance(neu, (int, float)) and not isinstance(alt, bool):
        if abs(alt - neu) > max(1e-9, REL_TOL * abs(alt)):
            return [f"{pfad}: {alt} gegen {neu}"]
        return []
    return [] if alt == neu else [f"{pfad}: {alt!r} gegen {neu!r}"]


def schreiben(name: str, daten: dict) -> None:
    DATA.mkdir(exist_ok=True)
    (DATA / C.DATEN[name]).write_text(json.dumps(daten, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", choices=list(ABSCHNITTE))
    ap.add_argument("--check", action="store_true", help="nachrechnen und mit data/ vergleichen, nichts schreiben")
    args = ap.parse_args()
    rc = 0
    for name, f in ABSCHNITTE.items():
        if args.only and name != args.only:
            continue
        neu = json.loads(json.dumps(f()))
        if args.check:
            alt = json.loads((DATA / C.DATEN[name]).read_text(encoding="utf-8"))
            fehler = vergleich(alt, neu)
            print(f"{name}: {'in Ordnung' if not fehler else str(len(fehler)) + ' Abweichungen'}")
            for e in fehler[:20]:
                print("   ", e)
            rc |= bool(fehler)
        else:
            schreiben(name, neu)
            print(f"{name}: geschrieben ({C.DATEN[name]})")
    return rc


if __name__ == "__main__":
    sys.exit(main())
