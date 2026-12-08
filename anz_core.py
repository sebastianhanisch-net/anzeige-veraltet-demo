"""Kern der Demo: Formeln der Vergleichsverfahren, exakte Kette für n = 2 und die kundenweise Simulation der Wartezeit-Anzeige.

Modell (alle Zahlen sind Modellannahmen, keine Park- oder Marktdaten): n Fahrgeschäfte mit je einer Abfertigung (Rate mu_j, exponentielle Abfertigungszeit),
Besucher kommen als Poisson-Strom mit Rate lam und stellen sich in genau einer Schlange an (FIFO). Die Tafel am Fahrgeschäft j zeigt (N_j + 1) / mu_j, das ist
die Zeit bis zum Ende der eigenen Fahrt bei N_j Besuchern vor einem; Besucher, die der Tafel folgen, wählen die kleinste Zahl (Gleichstand zufällig), die übrigen
wählen gleichverteilt. Zeiteinheit: mittlere Abfertigungszeit eines Fahrgeschäfts mit Rate 1. Zähleinheit: mittlere Wartezeit von der Ankunft bis zum Einstieg
(ohne Fahrt); „Gesamtzeit“ wäre diese Zeit plus 1 / mu.

Drei Rechenwege: Formeln (M/M/1 je Fahrgeschäft, Zufallswahl), exakte Kette für n = 2 (Uniformisierung) und die kundenweise Simulation (Lindley-Rekursion je
Besucher, kein Ereignisstrom). Zufall: SplitMix64 (anz_rng.py), vektorisiert in `strom_u64`; die Gleichverteilten sind auf jeder Plattform bitgleich, die
Exponentialzahlen nutzen `np.log` (letzte Binärstelle plattformabhängig; Neu-Rechnen-Tests laufen deshalb als Band)."""

from __future__ import annotations

from dataclasses import dataclass
from math import floor

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
from scipy import optimize
from scipy.stats import poisson

from anz_rng import MASK, SplitMix64

# ---------------------------------------------------------------------------------------------------------------------------------------------------
# Formeln


def mm1_wq(lam_i: float, mu_i: float) -> float:
    """Mittlere Wartezeit bis Einstieg in einer M/M/1-Schlange; unendlich, wenn sie nicht stabil ist."""
    if lam_i >= mu_i:
        return float("inf")
    return lam_i / (mu_i * (mu_i - lam_i))


def split_wait(p, lam: float, mu) -> float:
    """Mittlere Wartezeit je Besucher bei fester Zufallsaufteilung mit den Anteilen p (Poisson-Zerlegung, je Fahrgeschäft eine M/M/1-Schlange)."""
    w = 0.0
    for pi, mi in zip(p, mu):
        if pi > 0:
            w += pi * mm1_wq(lam * pi, mi)
    return w


def uniform_split(n: int) -> np.ndarray:
    return np.full(n, 1.0 / n)


def prop_split(mu) -> np.ndarray:
    mu = np.asarray(mu, float)
    return mu / mu.sum()


def best_split(lam: float, mu) -> tuple[np.ndarray, float]:
    """Beste feste Aufteilung (minimiert die mittlere Wartezeit, konvexes Problem, SLSQP); Start: Aufteilung nach Raten.
    Gibt (Anteile, Wartezeit) zurück; die Auswahl hängt von keinem Zufalls-Seed ab."""
    mu = np.asarray(mu, float)
    n = len(mu)

    def obj(p):
        p = np.clip(p, 0, None)
        if np.any(lam * p >= mu * 0.999999):
            return 1e9 + 1e6 * float(np.sum(np.maximum(lam * p - mu * 0.999999, 0)))
        return split_wait(p, lam, mu)

    cons = [{"type": "eq", "fun": lambda p: np.sum(p) - 1.0}]
    p0 = prop_split(mu)
    best = None
    for start in (p0, uniform_split(n)):
        if np.any(lam * start >= mu):
            start = p0
        res = optimize.minimize(obj, start, method="SLSQP", bounds=[(0, 1)] * n, constraints=cons, options={"ftol": 1e-14, "maxiter": 500})
        if best is None or res.fun < best.fun:
            best = res
    p = np.clip(best.x, 0, None)
    p /= p.sum()
    return p, split_wait(p, lam, mu)


def raten_vektor(n: int, ungleich: bool) -> tuple[float, ...]:
    """Raten der Fahrgeschäfte (Mittel 1): gleich, oder gleichmäßig von 1,6 bis 0,4 abgestuft (n = 4: 1,6; 1,2; 0,8; 0,4)."""
    if not ungleich:
        return (1.0,) * n
    return tuple(round(1.6 - 1.2 * j / (n - 1), 10) for j in range(n))


def cobham(rho: float, r: float) -> dict:
    """Einzelfahrgeschäft, Abfertigungsrate 1, Last rho, Anteil r der Besucher mit Vorrang (nichtunterbrechend, gleiche Abfertigungszeit): mittlere Wartezeit
    der Vorrang-Besucher, der übrigen und aller Besucher; zum Vergleich ohne Vorrang (FIFO)."""
    w_vor = rho / (1 - r * rho)
    w_norm = rho / ((1 - r * rho) * (1 - rho))
    return {"vorrang": w_vor, "normal": w_norm, "mittel": r * w_vor + (1 - r) * w_norm, "fifo": rho / (1 - rho), "faktor_normal": 1 / (1 - r * rho)}


# ---------------------------------------------------------------------------------------------------------------------------------------------------
# Zufallsströme (SplitMix64, vektorisiert)

GAMMA = 0x9E3779B97F4A7C15
_M1 = np.uint64(0xBF58476D1CE4E5B9)
_M2 = np.uint64(0x94D049BB133111EB)
_S30, _S27, _S31, _S11 = np.uint64(30), np.uint64(27), np.uint64(31), np.uint64(11)


def strom_basis(seed: int, nr: int) -> int:
    """Startzustand des Stroms Nummer nr zum Zufalls-Seed: erste Ausgabe von SplitMix64 aus einer Mischung von Seed und Stromnummer."""
    return SplitMix64(((seed & MASK) * GAMMA + (nr + 1) * 0xD6E8FEB86659FD93) & MASK).next_u64()


def strom_u64(seed: int, nr: int, anzahl: int) -> np.ndarray:
    """Die ersten `anzahl` Ausgaben von SplitMix64(strom_basis(seed, nr)), vektorisiert (Ganzzahlarithmetik modulo 2^64, auf jeder Plattform gleich)."""
    z = np.uint64(strom_basis(seed, nr)) + np.arange(1, anzahl + 1, dtype=np.uint64) * np.uint64(GAMMA)
    z = (z ^ (z >> _S30)) * _M1
    z = (z ^ (z >> _S27)) * _M2
    return z ^ (z >> _S31)


def strom_u(seed: int, nr: int, anzahl: int) -> np.ndarray:
    """Gleichverteilt in [0, 1) mit 53 Bit (wie SplitMix64.random)."""
    return (strom_u64(seed, nr, anzahl) >> _S11).astype(np.float64) * (1.0 / (1 << 53))


def strom_exp(seed: int, nr: int, anzahl: int) -> np.ndarray:
    """Exponentialverteilt mit Mittel 1 (Inversion, wie SplitMix64.expovariate)."""
    return -np.log(1.0 - strom_u(seed, nr, anzahl))


# ---------------------------------------------------------------------------------------------------------------------------------------------------
# Kundenweise Simulation

SICHTEN = ("live", "periodisch", "verzoegert", "lastk")


@dataclass(frozen=True)
class Regel:
    """Wie die Tafel gesetzt und gelesen wird. sicht: live = aktueller Stand; periodisch = zu den Zeiten T, 2T, ... gesetzt, dazwischen alt (T = 0 heißt live);
    verzoegert = jeder sieht den Stand von vor delta; lastk = Mittel der Wartezeiten der letzten k eingestiegenen Besucher je Fahrgeschäft (leeres Fahrgeschäft
    zeigt 0). q > 0: Anzeige auf Stufen der Breite q gerundet (floor), Gleichstand zufällig. d < n: Besucher sehen nur d zufällig gewählte Tafeln.
    a: Anteil der Besucher, die der Tafel folgen; die übrigen wählen gleichverteilt."""

    sicht: str = "live"
    T: float = 0.0
    delta: float = 0.0
    k: int = 5
    q: float = 0.0
    d: int | None = None
    a: float = 1.0


def regel_aus_form(form: str, T: float, a: float = 1.0, d_bahnen: int | None = None) -> Regel:
    """Die Regel zu einem Eintrag der Formauswahl (constants.FORMEN) und dem Aktualisierungsabstand T."""
    sicht = "live" if T == 0 else "periodisch"
    if form == "fein":
        return Regel(sicht, T, a=a)
    if form.startswith("q"):
        return Regel(sicht, T, q=float(form[1:]), a=a)
    if form == "verz":
        return Regel("verzoegert", delta=T, a=a) if T > 0 else Regel("live", a=a)
    if form.startswith("k"):
        return Regel("lastk", k=int(form[1:]), a=a)
    if form.startswith("d"):
        return Regel(sicht, T, d=int(form[1:]) if d_bahnen is None else d_bahnen, a=a)
    raise ValueError(f"unbekannte Form {form!r}")


def lauf(mu, lam: float, regel: Regel, n_kunden: int = 20000, einschwing: int = 2000, seed: int = 1) -> float:
    """Mittlere Wartezeit bis zum Einstieg über die Besucher nach den ersten `einschwing` (ein Lauf). Ankünfte, Abfertigungszeiten, Münzwürfe und Auswahlschlüssel
    hängen nur vom Zufalls-Seed ab, nicht von der Regel (gemeinsame Zufallszahlen für gepaarte Vergleiche)."""
    if regel.sicht not in SICHTEN:
        raise ValueError(f"unbekannte Sicht {regel.sicht!r}")
    mu_l = [float(x) for x in mu]
    n = len(mu_l)
    if not 0 <= einschwing < n_kunden:
        raise ValueError("Es müssen Besucher nach dem Einschwingen übrig bleiben")
    if lam <= 0 or min(mu_l) <= 0:
        raise ValueError("Ankunftsrate und Abfertigungsraten müssen positiv sein")
    d = n if regel.d is None else regel.d
    if not 1 <= d <= n:
        raise ValueError("d muss zwischen 1 und n liegen")
    N = n_kunden
    t_arr = np.cumsum(strom_exp(seed, 0, N) / lam).tolist()
    S = strom_exp(seed, 1, N).tolist()
    coin = strom_u(seed, 2, N).tolist()
    zuf = np.minimum((strom_u(seed, 3, N) * n).astype(np.int64), n - 1).tolist()
    tie = strom_u(seed, 4, N * n).reshape(N, n).tolist()
    tafeln = None
    if d < n:
        tafeln = np.argsort(strom_u(seed, 5, N * n).reshape(N, n), axis=1)[:, :d].tolist()
    alle = list(range(n))
    arr = [[] for _ in range(n)]      # Ankunftszeiten je Fahrgeschäft
    dep = [[] for _ in range(n)]      # Abgangszeiten (Ende der Fahrt), aufsteigend
    start = [[] for _ in range(n)]    # Einstiegszeiten, aufsteigend
    wts = [[] for _ in range(n)]      # Wartezeiten in Einstiegsreihenfolge
    pa = [0] * n                      # Zeiger für „Ankünfte bis tau“ (tau wächst mit der Zeit)
    pd = [0] * n
    ps = [0] * n
    frei = [0.0] * n
    snap = [0] * n
    snap_periode = -1
    a, q, T, delta, k, sicht = regel.a, regel.q, regel.T, regel.delta, regel.k, regel.sicht
    if sicht == "periodisch" and T <= 0:
        sicht = "live"
    summe = 0.0
    zaehl = 0
    for i in range(N):
        t = t_arr[i]
        if coin[i] >= a:
            j = zuf[i]
        else:
            cand = tafeln[i] if tafeln is not None else alle
            ti = tie[i]
            if sicht == "lastk":
                best = None
                j = 0
                for jj in cand:
                    dep_j = dep[jj]
                    p = pd[jj]
                    while p < len(dep_j) and dep_j[p] <= t:
                        p += 1
                    pd[jj] = p
                    nn = len(arr[jj]) - p
                    if nn == 0:
                        D = 0.0
                    else:
                        st = start[jj]
                        m = ps[jj]
                        while m < len(st) and st[m] <= t:
                            m += 1
                        ps[jj] = m
                        if m == 0:
                            D = 0.0
                        else:
                            lo = m - k if m > k else 0
                            D = sum(wts[jj][lo:m]) / (m - lo)
                    if q > 0:
                        D = floor(D / q)
                    key = (D, ti[jj])
                    if best is None or key < best:
                        best = key
                        j = jj
            else:
                if sicht == "periodisch":
                    per = int(t // T)
                    if per != snap_periode:
                        tau = per * T
                        for jj in range(n):
                            al, dl = arr[jj], dep[jj]
                            p = pa[jj]
                            while p < len(al) and al[p] <= tau:
                                p += 1
                            pa[jj] = p
                            r = pd[jj]
                            while r < len(dl) and dl[r] <= tau:
                                r += 1
                            pd[jj] = r
                            snap[jj] = p - r
                        snap_periode = per
                    counts = snap
                else:
                    tau = t if sicht == "live" else t - delta
                    counts = snap
                    for jj in range(n):
                        al, dl = arr[jj], dep[jj]
                        p = pa[jj]
                        while p < len(al) and al[p] <= tau:
                            p += 1
                        pa[jj] = p
                        r = pd[jj]
                        while r < len(dl) and dl[r] <= tau:
                            r += 1
                        pd[jj] = r
                        snap[jj] = p - r
                best = None
                j = 0
                for jj in cand:
                    D = (counts[jj] + 1.0) / mu_l[jj]
                    if q > 0:
                        D = floor(D / q)
                    key = (D, ti[jj])
                    if best is None or key < best:
                        best = key
                        j = jj
        s = t if t > frei[j] else frei[j]
        w = s - t
        frei[j] = s + S[i] / mu_l[j]
        arr[j].append(t)
        dep[j].append(frei[j])
        start[j].append(s)
        wts[j].append(w)
        if i >= einschwing:
            summe += w
            zaehl += 1
    return summe / zaehl


def laeufe(mu, lam: float, regel: Regel, wiederholungen: int, n_kunden: int, einschwing: int, seed0: int) -> np.ndarray:
    """Mittlere Wartezeit je Lauf für die Zufalls-Seeds seed0, seed0 + 1, ... (unabhängige Läufe; gleiche Zufalls-Seeds = gepaarte Läufe)."""
    return np.array([lauf(mu, lam, regel, n_kunden, einschwing, seed0 + r) for r in range(wiederholungen)])


def mittel_se(werte) -> tuple[float, float]:
    """Mittel und Standardfehler des Mittels über die Läufe."""
    werte = np.asarray(werte, float)
    if len(werte) < 2:
        return float(werte.mean()), float("nan")
    return float(werte.mean()), float(werte.std(ddof=1) / np.sqrt(len(werte)))


# ---------------------------------------------------------------------------------------------------------------------------------------------------
# Exakte Kette für n = 2 (Zustand (N1, N2), bei K je Fahrgeschäft gekappt), Uniformisierung


def _erzeuger(K: int, mu, l1, l2):
    S = (K + 1) ** 2
    idx = np.arange(S)
    A = idx // (K + 1)
    B = idx % (K + 1)
    l1 = np.broadcast_to(np.asarray(l1, float), (S,))
    l2 = np.broadcast_to(np.asarray(l2, float), (S,))
    rows, cols, vals = [], [], []
    m = A < K
    rows.append(idx[m])
    cols.append(idx[m] + (K + 1))
    vals.append(l1[m])
    m = B < K
    rows.append(idx[m])
    cols.append(idx[m] + 1)
    vals.append(l2[m])
    m = A > 0
    rows.append(idx[m])
    cols.append(idx[m] - (K + 1))
    vals.append(np.full(int(m.sum()), mu[0]))
    m = B > 0
    rows.append(idx[m])
    cols.append(idx[m] - 1)
    vals.append(np.full(int(m.sum()), mu[1]))
    Q = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(S, S))
    return (Q - sp.diags(np.asarray(Q.sum(1)).ravel())).tocsr()


def _konfig(K: int, mu):
    """0: Fahrgeschäft 1 angezeigt kürzer, 1: Fahrgeschäft 2 kürzer, 2: Gleichstand."""
    idx = np.arange((K + 1) ** 2)
    A = idx // (K + 1)
    B = idx % (K + 1)
    D1 = (A + 1.0) / mu[0]
    D2 = (B + 1.0) / mu[1]
    return np.where(D1 < D2 - 1e-12, 0, np.where(D1 > D2 + 1e-12, 1, 2)), A, B


def _raten(c: int, lam: float, a: float) -> tuple[float, float]:
    w = {0: (1.0, 0.0), 1: (0.0, 1.0), 2: (0.5, 0.5)}[c]
    return lam * (a * w[0] + (1 - a) * 0.5), lam * (a * w[1] + (1 - a) * 0.5)


def exakt_n2(mu, lam: float, T: float, a: float = 1.0, K: int = 40) -> tuple[float, float]:
    """Exakte mittlere Wartezeit bis Einstieg für zwei Fahrgeschäfte; T = 0: Tafel live, T > 0: zu den Zeiten T, 2T, ... gesetzt.
    Rückgabe (Wartezeit, Kappungsmasse): die Wahrscheinlichkeit, dass ein Fahrgeschäft die Kappung K erreicht; je kleiner, desto genauer."""
    mu = np.asarray(mu, float)
    S = (K + 1) ** 2
    cfg, A, B = _konfig(K, mu)
    if T == 0:
        l1 = np.zeros(S)
        l2 = np.zeros(S)
        for c in range(3):
            r1, r2 = _raten(c, lam, a)
            l1[cfg == c] = r1
            l2[cfg == c] = r2
        Q = _erzeuger(K, mu, l1, l2)
        M = Q.T.tolil()
        M[S - 1, :] = 1.0
        rhs = np.zeros(S)
        rhs[S - 1] = 1.0
        dist = spl.spsolve(M.tocsc(), rhs)
    else:
        P = np.zeros((S, S))
        F = np.zeros((S, S))
        L = lam + mu.sum()
        x = L * T
        kmax = int(poisson.ppf(1 - 1e-14, x)) + 10
        pm = poisson.pmf(np.arange(kmax + 1), x)
        sf = poisson.sf(np.arange(kmax + 1), x)
        for c in range(3):
            sel = np.nonzero(cfg == c)[0]
            if sel.size == 0:
                continue
            r1, r2 = _raten(c, lam, a)
            Q = _erzeuger(K, mu, r1, r2)
            U = (sp.identity(S, format="csr") + Q / L).tocsr()
            UT = U.T.tocsr()
            V = np.zeros((S, sel.size))
            V[sel, np.arange(sel.size)] = 1.0          # Zeilen der gewählten Zustände von U^k, transponiert gespeichert
            accP = pm[0] * V
            accF = sf[0] * V
            for kk in range(1, kmax + 1):
                V = UT @ V
                accP += pm[kk] * V
                accF += sf[kk] * V
            P[sel] = accP.T
            F[sel] = accF.T / L
        M = P.T - np.eye(S)
        M[-1, :] = 1.0
        rhs = np.zeros(S)
        rhs[-1] = 1.0
        pi = np.linalg.solve(M, rhs)
        pi = np.clip(pi, 0, None)
        pi /= pi.sum()
        dist = (pi @ F) / T
    dist = np.clip(dist, 0, None)
    dist /= dist.sum()
    lq = float((dist * (np.maximum(A - 1, 0) + np.maximum(B - 1, 0))).sum())
    kappung = float(dist[(A == K) | (B == K)].sum())
    return lq / lam, kappung


def freihaltung_gitter() -> dict:
    """Rasterprüfung (nur Formeln, kein Zufall): starre Freihaltung gegen Vorrang bei einer Abfertigung mit Rate 1. Last rho, Anteil r Reservierte, Freihalteanteil f der
    Abfertigung nur für Reservierte (eigene M/M/1 mit Rate f), der Rest 1 - f für die übrigen. Gezählt wird, wie oft die Freihaltung bei stabilen Teilschlangen für beide
    Gruppen zugleich besser ist als Vorrang und wie oft das Mittel über alle Besucher besser ist als ohne Vorrang."""
    kombi = stabil = beide = mittel = 0
    for i in range(10):
        rho = 0.5 + 0.05 * i
        for r in (0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6):
            for j in range(1, 20):
                f = 0.05 * j
                kombi += 1
                lr, ln = r * rho, (1 - r) * rho
                if not (lr < f and ln < 1 - f):
                    continue
                stabil += 1
                wr_f = lr / (f * (f - lr))
                wn_f = ln / ((1 - f) * (1 - f - ln))
                c = cobham(rho, r)
                if wr_f < c["vorrang"] - 1e-12 and wn_f < c["normal"] - 1e-12:
                    beide += 1
                if r * wr_f + (1 - r) * wn_f < c["fifo"] - 1e-12:
                    mittel += 1
    return {"kombinationen": kombi, "stabil": stabil, "beide_besser": beide, "mittel_besser": mittel}
