"""Kennzahlen, Verdikte und der Einzellauf. Die Verdikte sind reine Funktionen: (Art, Text), die App ruft `getattr(st, Art)(Text)`,
tests/test_verdicts.py prüft Schwellen und jede Zahl im Text an handgesetzten Zeilen.

Zähleinheit überall: mittlere Wartezeit von der Ankunft bis zum Einstieg in Abfertigungszeiten (ohne Fahrt). Alle Zahlen sind Modellannahmen."""

from __future__ import annotations

import math
from dataclasses import dataclass

import anz_constants as C
import anz_core as K


# ---------------------------------------------------------------------------------------------------------------------------------------------------
# Darstellung

def zahl(x: float, stellen: int = 2) -> str:
    """Zahl mit Dezimalkomma."""
    return f"{x:.{stellen}f}".replace(".", ",")


def prozent(x: float, stellen: int = 0) -> str:
    """Anteil (0 bis 1) als Prozentangabe mit Dezimalkomma."""
    return zahl(100 * x, stellen) + " %"


def ganz(n: int) -> str:
    """Ganze Zahl mit Tausenderpunkt."""
    return f"{n:,}".replace(",", ".")


def tafel_zahl(w: float | None) -> str:
    """Wartezeit oder „instabil“, wenn die Rechnung keinen endlichen Wert hat."""
    return "instabil" if w is None or math.isinf(w) else zahl(w)


# ---------------------------------------------------------------------------------------------------------------------------------------------------
# Szenario der Seitenleiste

@dataclass(frozen=True)
class Settings:
    n: int = C.DEFAULT_N
    last: float = C.DEFAULT_LAST
    raten: str = C.DEFAULT_RATEN
    t: float = C.DEFAULT_T
    a: float = C.DEFAULT_A
    form: str = C.DEFAULT_FORM
    seed: int = C.DEFAULT_SEED

    @property
    def mu(self) -> tuple[float, ...]:
        return K.raten_vektor(self.n, self.raten == "ungleich")

    @property
    def lam(self) -> float:
        return self.last * sum(self.mu)


def referenzen(s: Settings) -> dict:
    """Die Vergleichsverfahren ohne Tafel (Formeln): gleichverteilter Zufall, Zufall nach Raten, beste feste Aufteilung. None = instabil."""
    mu, lam = s.mu, s.lam
    w_g = K.split_wait(K.uniform_split(s.n), lam, mu)
    w_r = K.split_wait(K.prop_split(mu), lam, mu)
    p, w_b = K.best_split(lam, mu)
    return {"gleich": None if math.isinf(w_g) else w_g, "raten": w_r, "best": w_b, "p_best": tuple(float(x) for x in p)}


# ---------------------------------------------------------------------------------------------------------------------------------------------------
# Reiter 1: Schwelle T*

def schwelle(ts, ws, zufall: float) -> dict:
    """Aktualisierungsabstand, ab dem die Tafel schlechter ist als der Zufall (linear zwischen den gemessenen Werten interpoliert).
    art: 'schon_live' (schon die aktuelle Tafel ist nicht besser), 'schnitt' (tstar zwischen lo und hi) oder 'kein' (bis zum größten gemessenen T besser)."""
    if ws[0] >= zufall:
        return {"art": "schon_live", "tstar": 0.0}
    for i in range(len(ts) - 1):
        d0, d1 = ws[i] - zufall, ws[i + 1] - zufall
        if d0 < 0 <= d1:
            return {"art": "schnitt", "tstar": ts[i] + (ts[i + 1] - ts[i]) * (-d0) / (d1 - d0), "lo": ts[i], "hi": ts[i + 1]}
    return {"art": "kein", "tstar": None, "bis": ts[-1]}


def vergleich_mit_band(w: float, se: float, referenz: float) -> str:
    """'schlechter', 'besser' oder 'offen': Abstand zur Referenz größer als BAND_FAKTOR Standardfehler."""
    if w > referenz + C.BAND_FAKTOR * se:
        return "schlechter"
    if w < referenz - C.BAND_FAKTOR * se:
        return "besser"
    return "offen"


def verdict_schwelle(zelle: dict, T: float, meta: dict) -> tuple[str, str]:
    """Verdikt des Reiters 1 für eine gemessene Zelle (n, Last) bei dem Aktualisierungsabstand T."""
    ts, ws, ses = zelle["T"], zelle["w"], zelle["se"]
    i = ts.index(T)
    sch = schwelle(ts, ws, zelle["zufall"])
    lauf_text = f"{meta['laeufe']} Läufe zu je {ganz(meta['besucher_je_lauf'])} Besuchern"
    kopf = (f"{zelle['n']} gleiche Fahrgeschäfte, Last {prozent(zelle['last'])}: gleichverteilter Zufall {zahl(zelle['zufall'])}, Tafel live {zahl(ws[0])}, "
            f"bei T = {zahl(T, 0)} {zahl(ws[i])}")
    if sch["art"] == "schnitt":
        ende = f"Schlechter als der Zufall wird die Tafel ab T ≈ {zahl(sch['tstar'], 1)} (zwischen T = {zahl(sch['lo'], 0)} und {zahl(sch['hi'], 0)} linear interpoliert)."
    elif sch["art"] == "kein":
        ende = f"Bis T = {zahl(sch['bis'], 0)} bleibt die Tafel besser als der Zufall; eine Schwelle liegt darüber."
    else:
        ende = "Schon die aktuelle Tafel ist hier nicht besser als der Zufall."
    urteil = vergleich_mit_band(ws[i], ses[i], zelle["zufall"])
    art = {"schlechter": "warning", "besser": "success", "offen": "info"}[urteil]
    return art, f"{kopf}. {ende} ({lauf_text}, alle Besucher folgen der Tafel.)"


def verdict_exakt(schw: dict, simuliert: dict | None) -> tuple[str, str]:
    """Verdikt der exakten Kette n = 2 (Last 50 % oder 70 %): exakte Schwelle neben der simulierten."""
    text = f"Zwei gleiche Fahrgeschäfte, Last {prozent(schw['last'])}: Die exakte Rechnung (Kette mit Kappung K = {C.EXAKT_K}) gibt die Schwelle T* = {zahl(schw['tstar'], 2)}"
    if simuliert is not None and simuliert["art"] == "schnitt":
        text += f"; die Simulation der Messreihe (Reiter 1) gibt {zahl(simuliert['tstar'], 2)}."
    else:
        text += "."
    return "info", text


def auszaehlung_raster(raster: dict, T: float, gegner: str) -> dict:
    """Zählt die Zufallsinstanzen, in denen die Tafel bei T schlechter / besser / nicht unterscheidbar ist als der Gegner ('gleich' = gleichverteilter Zufall, nur
    Instanzen mit stabilem Zufall; 'best' = beste feste Aufteilung, alle Instanzen). Gleichstand heißt: Abstand höchstens BAND_FAKTOR Standardfehler."""
    z = {"schlechter": 0, "besser": 0, "offen": 0}
    for x in raster["instanzen"]:
        ref = x["w_gleich"] if gegner == "gleich" else x["w_best"]
        if ref is None:
            continue
        i = x["T"].index(T)
        z[vergleich_mit_band(x["w"][i], x["se"][i], ref)] += 1
    z["n"] = sum(z.values())
    return z


def auszaehlung_nach_sigma(raster: dict, T: float, sigma: float, gegner: str = "gleich") -> dict:
    sub = {**raster, "instanzen": [x for x in raster["instanzen"] if x["sigma"] == sigma]}
    return auszaehlung_raster(sub, T, gegner)


def instabil_anteil(raster: dict, sigma: float | None = None) -> tuple[int, int]:
    """(instabile Instanzen, alle Instanzen) des Erzeugers, gesamt oder bei einer Streuung sigma der Raten."""
    st = raster["stabilitaet"]
    keys = [str(sigma)] if sigma is not None else list(st)
    return sum(st[k]["instabil"] for k in keys), sum(st[k]["instanzen"] for k in keys)


def verdict_raster(raster: dict, T: float) -> tuple[str, str]:
    """Verdikt der Zufallsinstanzen bei T (nur für T aus dem gemessenen Raster)."""
    g = auszaehlung_raster(raster, T, "gleich")
    b = auszaehlung_raster(raster, T, "best")
    inst, alle = instabil_anteil(raster)
    meta = raster["meta"]
    text = (f"{meta['instanzen']} Zufallsinstanzen (2 bis 6 Fahrgeschäfte, Last 40 bis 95 %, je Instanz {meta['laeufe']} Läufe zu {ganz(meta['besucher_je_lauf'])} Besuchern): "
            f"Bei T = {zahl(T, 0)} ist die Tafel schlechter als die beste feste Aufteilung in {b['schlechter']} von {b['n']} Instanzen und schlechter als der gleichverteilte "
            f"Zufall in {g['schlechter']} von {g['n']} Instanzen, in denen dieser stabil ist. Der gleichverteilte Zufall ist in {prozent(inst / alle, 1)} aller {ganz(alle)} Instanzen des "
            f"Erzeugers instabil, darum ist er allein kein fairer Gegner.")
    art = "warning" if b["schlechter"] > b["besser"] else "info"
    return art, text


def schwelle_ungleich(zeile: dict) -> dict:
    """Schwelle der Tafel gegen die beste feste Aufteilung bei ungleichen Raten (n = 4)."""
    return schwelle(zeile["T"], zeile["w"], zeile["w_best"])


def verdict_ungleich(zeile: dict, T: float) -> tuple[str, str]:
    """Verdikt der ungleichen Raten (1,6; 1,2; 0,8; 0,4), Last 70 und 80 % (die Messreihe enthält zusätzlich 60 %)."""
    i = zeile["T"].index(T)
    sch = schwelle_ungleich(zeile)
    text = (f"Raten 1,6; 1,2; 0,8; 0,4, Last {prozent(zeile['last'])}: gleichverteilter Zufall {tafel_zahl(zeile['w_gleich'])}, Zufall nach Raten {zahl(zeile['w_raten'])}, "
            f"beste feste Aufteilung {zahl(zeile['w_best'])}; Tafel live {zahl(zeile['w'][0])}, bei T = {zahl(T, 0)} {zahl(zeile['w'][i])}. ")
    if sch["art"] == "schnitt":
        text += f"Gegen die beste feste Aufteilung wird die Tafel ab T ≈ {zahl(sch['tstar'], 1)} schlechter."
    elif sch["art"] == "kein":
        text += f"Gegen die beste feste Aufteilung bleibt die Tafel bis T = {zahl(sch['bis'], 0)} besser."
    else:
        text += "Schon die aktuelle Tafel ist nicht besser als die beste feste Aufteilung."
    urteil = vergleich_mit_band(zeile["w"][i], zeile["se"][i], zeile["w_best"])
    return {"schlechter": "warning", "besser": "success", "offen": "info"}[urteil], text


# ---------------------------------------------------------------------------------------------------------------------------------------------------
# Reiter 2: Anteil a

def anteil_spalte(anteil: dict, T: float) -> list[tuple[float, float, float]]:
    """(a, Wartezeit, Standardfehler) für ein gemessenes T; a = 0 ist die gleichverteilte Zufallswahl derselben Läufe."""
    j = anteil["T"].index(T)
    return [(a, anteil["w"][i][j], anteil["se"][i][j]) for i, a in enumerate(anteil["a"])]


def bester_anteil(anteil: dict, T: float) -> tuple[float, float, float, bool]:
    """(a*, Wartezeit, Standardfehler, getrennt). Bei T > 0 wurde a* auf anderen Zufalls-Seeds gewählt (getrennt = True), bei T = 0 ist es der kleinste gemessene Wert
    der Tabelle (Auswahl und Bewertung auf denselben Läufen)."""
    for g in anteil["gepaart"]:
        if g["T"] == T:
            return g["astar"], g["w_astar"], g["se_astar"], True
    spalte = [x for x in anteil_spalte(anteil, T) if x[0] > 0]
    a, w, se = min(spalte, key=lambda x: x[1])
    return a, w, se, False


def verdict_anteil(anteil: dict, T: float, a: float) -> tuple[str, str]:
    """Verdikt des Reiters 2 für ein gemessenes T und den gewählten Anteil a (muss in der Tabelle stehen)."""
    meta = anteil["meta"]
    spalte = {x[0]: x for x in anteil_spalte(anteil, T)}
    zufall = spalte[0.0][1]
    w_a, se_a = spalte[a][1], spalte[a][2]
    w_eins = spalte[1.0][1]
    a_best, w_best, se_best, getrennt = bester_anteil(anteil, T)
    text = (f"{meta['n']} gleiche Fahrgeschäfte, Last {prozent(meta['last'])}, T = {zahl(T, 0)}: gleichverteilter Zufall {zahl(zufall)}; folgen alle Besucher der Tafel, "
            f"wartet man {zahl(w_eins)}; folgen {prozent(a)}, {zahl(w_a)}. ")
    if getrennt:
        text += f"Im Rückblick am besten ist ein Anteil von {prozent(a_best)} ({zahl(w_best)}; Auswahl auf anderen Zufalls-Seeds als die Bewertung). "
    else:
        text += f"Der kleinste gemessene Wert liegt bei einem Anteil von {prozent(a_best)} ({zahl(w_best)}; hier ohne getrennte Auswahl). "
    text += f"({meta['laeufe']} Läufe zu je {ganz(meta['besucher_je_lauf'])} Besuchern.)"
    art = {"schlechter": "warning", "besser": "success", "offen": "info"}[vergleich_mit_band(w_a, se_a, zufall)]      # das Urteil gilt dem gewählten Anteil
    return art, text


# ---------------------------------------------------------------------------------------------------------------------------------------------------
# Reiter 3: Gestaltung

def rund_spalte(rund: dict, T: float) -> list[dict]:
    """Zellen der gerundeten Tafel bei einem gemessenen T, nach Stufenbreite q sortiert (q = 0: ungerundet)."""
    return sorted((z for z in rund["zellen"] if z["T"] == T), key=lambda z: z["q"])


def verdict_rund(rund: dict, T: float) -> tuple[str, str]:
    """Verdikt der gerundeten Tafel bei T: ungerundet gegen die beste gemessene Stufenbreite, mit dem Zufall derselben Läufe."""
    spalte = rund_spalte(rund, T)
    fein = next(z for z in spalte if z["q"] == 0)
    beste = min((z for z in spalte if z["q"] > 0), key=lambda z: z["w"])
    zufall = rund["zufall_sim"]
    text = (f"4 gleiche Fahrgeschäfte, Last {prozent(rund['last'])}, T = {zahl(T, 0)}: gleichverteilter Zufall {zahl(zufall)} (Formel {zahl(rund['zufall_formel'])}); "
            f"ungerundet {zahl(fein['w'])}; ")
    if beste["w"] < fein["w"] - C.BAND_FAKTOR * math.hypot(beste["se"], fein["se"]):
        text += f"auf Stufen von {zahl(beste['q'], 0)} gerundet {zahl(beste['w'])} (beste gemessene Stufe, auf denselben Läufen gewählt). Rundung erzeugt Gleichstände, und bei Gleichstand wird zufällig gewählt."
        art = "success"
    else:
        text += f"keine gemessene Stufe ist besser (beste: Stufen von {zahl(beste['q'], 0)} mit {zahl(beste['w'])})."
        art = "info"
    return art, text


def verdict_lastk(lastk: list[dict]) -> tuple[str, str]:
    """Verdikt der Tafel aus den letzten k Wartezeiten (leeres Fahrgeschäft zeigt 0): größtes k bei der höchsten Last gegen den Zufall derselben Läufe."""
    z = max(lastk, key=lambda x: x["last"])
    kmax = max(z["k"], key=int)
    w = z["k"][kmax]
    text = (f"4 gleiche Fahrgeschäfte, Last {prozent(z['last'])}: gleichverteilter Zufall {zahl(z['zufall_sim'])} (Formel {zahl(z['zufall_formel'])}), "
            f"aktuelle Tafel {zahl(z['live'])}, Mittel der letzten {kmax} Wartezeiten {zahl(w['w'])}")
    if w["d"] > C.BAND_FAKTOR * w["se_d"]:
        return "warning", text + f": {zahl(w['d'])} über dem Zufall (gepaart gemessen). Je größer k, desto älter die Zahl."
    return "info", text + "."


def verdict_verzoegert(verz: dict, T: float) -> tuple[str, str]:
    """Verdikt der laufend verzögerten gegen die alle T gesetzte Tafel (T = Verzögerung δ)."""
    z = next(x for x in verz["zeilen"] if x["delta"] == T)
    text = (f"4 gleiche Fahrgeschäfte, Last {prozent(verz['last'])}, Verzögerung beziehungsweise T = {zahl(T, 0)}: laufend verzögert {zahl(z['w_verz'])}, "
            f"alle T gesetzt {zahl(z['w_periodisch'])}.")
    return "info", text + " Die laufend verzögerte Tafel ist im Mittel um die Verzögerung alt, die periodisch gesetzte um die Hälfte von T."


def zwei_zeile(zwei: list[dict], n: int, last: float) -> dict | None:
    for z in zwei:
        if z["n"] == n and abs(z["last"] - last) < 1e-9:
            return z
    return None


def verdict_zwei(z: dict, T: float) -> tuple[str, str]:
    """Verdikt „nur zwei zufällige Tafeln“ gegen alle Tafeln bei einem gemessenen T."""
    i = z["T"].index(T)
    d2, alle = z["d2"][i], z["alle"][i]
    text = (f"{z['n']} gleiche Fahrgeschäfte, Last {prozent(z['last'])}, T = {zahl(T, 0)}: gleichverteilter Zufall {zahl(z['zufall'])}; alle Tafeln sichtbar {zahl(alle)}, "
            f"zwei zufällige Tafeln {zahl(d2)}.")
    if d2 < alle - C.BAND_FAKTOR * math.hypot(z["se_d2"][i], z["se_alle"][i]):
        return "success", text + " Bei älterer Tafel ist die kleinere Auswahl besser."
    if d2 > alle + C.BAND_FAKTOR * math.hypot(z["se_d2"][i], z["se_alle"][i]):
        return "warning", text + " Bei aktueller Tafel ist die kleinere Auswahl schlechter (vermutlich, weil nicht mehr das kürzeste von allen gewählt wird)."
    return "info", text + " Kein Unterschied außerhalb des Messfehlers."


# ---------------------------------------------------------------------------------------------------------------------------------------------------
# Einzellauf in der App

def live_messen(s: Settings) -> dict:
    """Misst das gewählte Szenario neu: LIVE_LAEUFE Läufe zu je LIVE_KUNDEN Besuchern, dieselben Zufalls-Seeds für die Tafel und für den gleichverteilten Zufall
    (gepaart), bei n = 2 und ungerundeter Tafel zusätzlich die exakte Kette. Das Ergebnis ist eine Stichprobe, kein Wert der Messreihen."""
    regel = K.regel_aus_form(s.form, s.t, s.a)
    w = K.laeufe(s.mu, s.lam, regel, C.LIVE_LAEUFE, C.LIVE_KUNDEN, C.LIVE_EINSCHWING, s.seed)
    w0 = K.laeufe(s.mu, s.lam, K.Regel(a=0.0), C.LIVE_LAEUFE, C.LIVE_KUNDEN, C.LIVE_EINSCHWING, s.seed)
    m, se = K.mittel_se(w)
    m0, se0 = K.mittel_se(w0)
    dm, dse = K.mittel_se(w - w0)
    exakt = None
    if s.n == 2 and s.form == "fein":
        wx, kap = K.exakt_n2(s.mu, s.lam, s.t, s.a, C.EXAKT_K)
        exakt = {"w": wx, "kappung": kap}
    return {"w": m, "se": se, "zufall_sim": m0, "se_zufall_sim": se0, "d": dm, "se_d": dse, "exakt": exakt, "refs": referenzen(s)}


def verdict_live(s: Settings, r: dict) -> tuple[str, str]:
    """Verdikt des Einzellaufs: die Tafel gegen die beste feste Aufteilung (Formel). Der Standardfehler gilt für die Läufe, nicht für die Messreihe."""
    refs = r["refs"]
    text = (f"Ihr Szenario ({C.LIVE_LAEUFE} Läufe zu je {ganz(C.LIVE_KUNDEN)} Besuchern): Tafel {zahl(r['w'])} (Standardfehler {zahl(r['se'], 2)}); "
            f"gleichverteilter Zufall {tafel_zahl(refs['gleich'])}, beste feste Aufteilung {zahl(refs['best'])}.")
    urteil = vergleich_mit_band(r["w"], r["se"], refs["best"])
    if urteil == "schlechter":
        text += " Die Tafel ist hier schlechter als die beste feste Aufteilung."
    elif urteil == "besser":
        text += " Die Tafel ist hier besser als die beste feste Aufteilung."
    else:
        text += " Der Unterschied zur besten festen Aufteilung liegt im Messfehler."
    return {"schlechter": "warning", "besser": "success", "offen": "info"}[urteil], text
