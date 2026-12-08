"""Orakel-Tests (ORACLE-PLAYBOOK §2, Warteschlangen): die Rechenwege der Demo gegen andere Rechenwege.

1. Exakte Kette n = 2 (Uniformisierung) gegen geschlossene Formel (Zufallswahl = M/M/1), gegen die Matrixexponentialfunktion (Blockmatrix, scipy) und gegen Werte der
   Vormessung (Matrixexponential mit Simpson-Regel, anderer Code).
2. Kundenweise Simulation (Lindley) gegen die exakte Kette, mit mindestens drei verschiedenen Zufalls-Seeds, Band von vier Standardfehlern.
3. Zwei Zähleinheiten: Wartezeit je Besucher gegen Zeitintegral der Schlangenlänge durch die Ankunftsrate (Satz von Little) aus einem unabhängigen ereignisgesteuerten Simulator.
4. Grenzfälle: T gegen 0 gleich live; T sehr groß und q sehr groß gleich Zufall; a = 0 gleich Zufall; d = n gleich alle Tafeln; Skalierung der Zeit; Zweigtest je Anzeigeform."""

import numpy as np
import pytest
import scipy.linalg as sla

import anz_core as K
from anz_rng import SplitMix64


# ------------------------------------------------------------------------------------------------------------------------------ 1. exakte Kette

def _exakt_expm(mu, lam, T, a, Kap):
    """Zweiter Rechenweg: Zustandsraum und Erzeuger in Schleifen gebaut, Übergangsmatrix und Zeitintegral über eine Blockmatrix mit scipy.linalg.expm."""
    S = (Kap + 1) ** 2
    zust = [(i, j) for i in range(Kap + 1) for j in range(Kap + 1)]
    idx = {z: s for s, z in enumerate(zust)}

    def erzeuger(r1, r2):
        Q = np.zeros((S, S))
        for (i, j), s in idx.items():
            if i < Kap:
                Q[s, idx[(i + 1, j)]] += r1
            if j < Kap:
                Q[s, idx[(i, j + 1)]] += r2
            if i > 0:
                Q[s, idx[(i - 1, j)]] += mu[0]
            if j > 0:
                Q[s, idx[(i, j - 1)]] += mu[1]
        Q -= np.diag(Q.sum(1))
        return Q

    def rate(i, j):
        d1, d2 = (i + 1) / mu[0], (j + 1) / mu[1]
        w = (1.0, 0.0) if d1 < d2 - 1e-12 else ((0.0, 1.0) if d2 < d1 - 1e-12 else (0.5, 0.5))
        return lam * (a * w[0] + (1 - a) * 0.5), lam * (a * w[1] + (1 - a) * 0.5)

    if T == 0:
        Q = np.zeros((S, S))
        for (i, j), s in idx.items():
            Q[s] = erzeuger(*rate(i, j))[s]
        M = Q.T.copy()
        M[-1, :] = 1.0
        rhs = np.zeros(S)
        rhs[-1] = 1.0
        dist = np.linalg.solve(M, rhs)
    else:
        P = np.zeros((S, S))
        F = np.zeros((S, S))
        for r in {rate(i, j) for (i, j) in zust}:
            Q = erzeuger(*r)
            blk = np.zeros((2 * S, 2 * S))
            blk[:S, :S] = Q
            blk[:S, S:] = np.eye(S)
            E = sla.expm(blk * T)
            for (i, j), s in idx.items():
                if rate(i, j) == r:
                    P[s] = E[s, :S]
                    F[s] = E[s, S:]
        M = P.T - np.eye(S)
        M[-1, :] = 1.0
        rhs = np.zeros(S)
        rhs[-1] = 1.0
        pi = np.linalg.solve(M, rhs)
        dist = (pi @ F) / T
    lq = sum(dist[s] * (max(i - 1, 0) + max(j - 1, 0)) for (i, j), s in idx.items())
    return lq / lam


@pytest.mark.parametrize("mu,lam,T,a", [((1, 1), 1.0, 0.0, 1.0), ((1, 1), 1.0, 2.0, 1.0), ((1.5, 0.5), 1.0, 1.0, 1.0), ((1, 1), 1.2, 3.0, 0.5), ((1.3, 0.7), 0.9, 0.0, 0.6)])
def test_uniformisierung_stimmt_mit_der_matrixexponentialfunktion(mu, lam, T, a):
    Kap = 11
    w, kap = K.exakt_n2(mu, lam, T, a, K=Kap)
    assert w == pytest.approx(_exakt_expm(mu, lam, T, a, Kap), rel=1e-8)
    assert 0 <= kap < 1            # bei so kleiner Kappung liegt Masse am Rand: hier zählt nur der Vergleich gleich gekappter Ketten


@pytest.mark.parametrize("lam,T", [(1.0, 0.0), (1.0, 3.0), (1.4, 0.0), (1.4, 5.0)])
def test_ohne_folgende_ist_der_zufall_eine_mm1_schlange(lam, T):
    """a = 0: jeder Besucher wirft eine Münze, jedes Fahrgeschäft ist M/M/1 mit Zulauf lam/2; die Tafel spielt keine Rolle (auch nicht T)."""
    w, kap = K.exakt_n2((1.0, 1.0), lam, T, a=0.0, K=40)
    assert w == pytest.approx((lam / 2) / (1.0 * (1.0 - lam / 2)), rel=1e-4)       # Rest: die Kappung bei K = 40 schneidet Masse ab (0,7^40 ist rund 6e-7)
    assert kap < 1e-4


@pytest.mark.parametrize("mu,lam,T,a,erwartet", [
    ((1, 1), 1.0, 0.0, 1.0, 0.4263), ((1, 1), 1.6, 0.0, 1.0, 1.9557), ((1.5, 0.5), 1.4, 0.0, 1.0, 1.2326), ((1, 1), 1.0, 0.5, 1.0, 0.5090),
    ((1, 1), 1.0, 2.0, 1.0, 0.7373), ((1, 1), 1.6, 1.0, 1.0, 2.2145), ((1, 1), 1.6, 3.0, 1.0, 2.8281), ((1.5, 0.5), 1.4, 1.0, 1.0, 1.3721), ((1, 1), 1.6, 2.0, 0.5, 2.5534)])
def test_exakte_kette_stimmt_mit_den_werten_der_vormessung(mu, lam, T, a, erwartet):
    """Gegenwerte aus einem anderen Code (Matrixexponential plus Simpson-Regel, Vormessung der Planung), auf vier Stellen."""
    w, kap = K.exakt_n2(mu, lam, T, a, K=40)
    assert w == pytest.approx(erwartet, abs=6e-5)
    assert kap < 1e-6


def test_live_tafel_mit_gleichen_raten_ist_besser_als_zufall_und_T_wirkt_monoton():
    wz = 0.7 / 0.3
    ws = [K.exakt_n2((1.0, 1.0), 1.4, T, 1.0, K=40)[0] for T in (0.0, 1.0, 2.0, 4.0, 6.0)]
    assert ws[0] < wz and all(x < y for x, y in zip(ws, ws[1:]))
    assert ws[-1] > wz                                   # bei T = 6 und Last 0,7 ist die Tafel schlechter als der Zufall (exakte Schwelle liegt bei 5,0)


# ------------------------------------------------------------------------------------------------------------------------------ 2. Simulation gegen Kette

def _band(werte, exakt, faktor=4.0):
    m, se = K.mittel_se(werte)
    assert abs(m - exakt) <= faktor * se + 1e-9, (m, se, exakt)


@pytest.mark.parametrize("lam,T,a", [(1.0, 0.0, 1.0), (1.6, 3.0, 1.0), (1.6, 2.0, 0.5), (1.0, 2.0, 1.0)])
def test_simulation_stimmt_mit_der_exakten_kette_bei_drei_zufalls_seed_gruppen(lam, T, a):
    exakt, _ = K.exakt_n2((1.0, 1.0), lam, T, a, K=40)
    regel = K.regel_aus_form("fein", T, a)
    for seed0 in (11000, 22000, 33000):          # je Gruppe eigene Zufalls-Seeds, nie ein Seed für mehrere Fälle
        _band(K.laeufe((1.0, 1.0), lam, regel, 6, 25000, 2500, seed0), exakt)


def test_simulation_bei_ungleichen_raten_stimmt_mit_der_exakten_kette():
    exakt, _ = K.exakt_n2((1.5, 0.5), 1.4, 1.0, 1.0, K=40)
    for seed0 in (44000, 55000, 66000):
        _band(K.laeufe((1.5, 0.5), 1.4, K.regel_aus_form("fein", 1.0), 6, 25000, 2500, seed0), exakt)


# ------------------------------------------------------------------------------------------------------------------------------ 3. zwei Zähleinheiten

def _ereignis_sim(n, lam, T, a, t_ende, t_warm, seed):
    """Unabhängiger Simulator: Ereignisstrom (Gillespie), gleiche Raten 1, Tafel (N + 1) alle T gesetzt. Rückgabe: mittlere Zahl Wartender / lam (Satz von Little)."""
    rng = np.random.default_rng(seed)
    N = [0] * n
    snap = [0] * n
    t, naechst, flaeche = 0.0, (T if T > 0 else float("inf")), 0.0
    while t < t_ende:
        rate = lam + sum(1 for x in N if x > 0)
        dt = rng.exponential(1.0 / rate)
        if t + dt >= naechst:
            dt = naechst - t
            if t + dt > t_warm:
                flaeche += sum(max(x - 1, 0) for x in N) * (t + dt - max(t, t_warm))
            t = naechst
            snap = list(N)
            naechst += T
            continue
        if t + dt > t_warm:
            flaeche += sum(max(x - 1, 0) for x in N) * (t + dt - max(t, t_warm))
        t += dt
        if rng.random() * rate < lam:
            if rng.random() < a:
                ref = N if T == 0 else snap
                kleinste = min(ref)
                j = int(rng.choice([i for i in range(n) if ref[i] == kleinste]))
            else:
                j = int(rng.integers(n))
            N[j] += 1
        else:
            busy = [i for i in range(n) if N[i] > 0]
            N[busy[int(rng.integers(len(busy)))]] -= 1
    return flaeche / (t_ende - t_warm) / lam


@pytest.mark.parametrize("n,lam,T", [(2, 1.4, 2.0), (4, 2.8, 4.0), (4, 2.0, 0.0)])
def test_wartezeit_je_besucher_stimmt_mit_dem_zeitintegral_der_schlangenlaenge(n, lam, T):
    ev = [_ereignis_sim(n, lam, T, 1.0, 12000.0, 500.0, 700 + r) for r in range(5)]
    kw = K.laeufe((1.0,) * n, lam, K.regel_aus_form("fein", T), 5, 25000, 2500, 800)
    m1, s1 = K.mittel_se(ev)
    m2, s2 = K.mittel_se(kw)
    assert abs(m1 - m2) <= 4.5 * (s1**2 + s2**2) ** 0.5


def test_gesamtzeit_ist_wartezeit_plus_fahrzeit_je_besucher():
    """Zähleinheit: die Tafel zeigt (N + 1) / mu, also Wartezeit plus Fahrzeit; die Demo zählt nur die Wartezeit. Bei Zufall und M/M/1 gilt W + 1/mu = 1/(mu - lam_i)."""
    rho = 0.7
    assert K.mm1_wq(rho, 1.0) + 1.0 == pytest.approx(1.0 / (1.0 - rho))


# ------------------------------------------------------------------------------------------------------------------------------ 4. Grenzfälle, Eigenschaften

def test_stroeme_stimmen_mit_splitmix64_ueberein():
    """Der vektorisierte Strom liefert dieselben 64-Bit-Zahlen wie die Klasse SplitMix64 (bitgleich), Gleichverteilte ebenso, Exponentialzahlen auf 1e-14."""
    r = SplitMix64(K.strom_basis(7, 3))
    assert [r.next_u64() for _ in range(50)] == [int(x) for x in K.strom_u64(7, 3, 50)]
    r = SplitMix64(K.strom_basis(7, 3))
    assert [r.random() for _ in range(50)] == list(K.strom_u(7, 3, 50))
    r = SplitMix64(K.strom_basis(7, 3))
    ref = np.array([r.expovariate(1.0) for _ in range(50)])
    assert np.allclose(K.strom_exp(7, 3, 50), ref, rtol=1e-13)
    assert K.strom_basis(7, 3) != K.strom_basis(7, 4) != K.strom_basis(8, 3)


def test_T_gegen_null_ist_live():
    live = K.lauf((1.0,) * 3, 2.1, K.Regel("live"), 8000, 800, 5)
    fast = K.lauf((1.0,) * 3, 2.1, K.Regel("periodisch", T=1e-9), 8000, 800, 5)
    assert fast == pytest.approx(live, rel=1e-9)
    assert K.lauf((1.0,) * 3, 2.1, K.Regel("periodisch", T=0.0), 8000, 800, 5) == live      # T = 0 heißt live


def test_sehr_grosses_T_und_sehr_grosse_stufen_und_a_null_sind_der_zufall():
    n, last = 4, 0.5
    wz = last / (1 - last)
    for regel in (K.Regel("periodisch", T=1e9), K.Regel(q=1e9), K.Regel(a=0.0)):
        _band(K.laeufe((1.0,) * n, last * n, regel, 8, 30000, 3000, 9100), wz)


def test_d_gleich_n_ist_alle_tafeln_und_zwei_tafeln_weichen_ab():
    n, lam = 4, 2.8
    alle = K.lauf((1.0,) * n, lam, K.Regel("periodisch", T=4.0), 6000, 600, 3)
    assert K.lauf((1.0,) * n, lam, K.Regel("periodisch", T=4.0, d=n), 6000, 600, 3) == alle
    assert K.lauf((1.0,) * n, lam, K.Regel("periodisch", T=4.0, d=2), 6000, 600, 3) != alle
    with pytest.raises(ValueError):
        K.lauf((1.0,) * n, lam, K.Regel(d=0), 100, 10, 1)
    with pytest.raises(ValueError):
        K.lauf((1.0,) * n, lam, K.Regel(d=5), 100, 10, 1)


def test_jede_anzeigeform_weicht_von_den_nachbarn_ab():
    """Zweigtest (keine Spalte aus lauter gleichen Zahlen): jede Form liefert auf derselben Instanz einen eigenen Wert."""
    n, lam = 4, 3.2
    formen = ["fein", "q2", "q6", "q12", "verz", "k1", "k5", "k20", "d2"]
    werte = {f: K.lauf((1.0,) * n, lam, K.regel_aus_form(f, 4.0), 20000, 2000, 17) for f in formen}
    assert len(set(werte.values())) == len(formen), werte
    assert werte["fein"] != K.lauf((1.0,) * n, lam, K.Regel("live"), 20000, 2000, 17)


def test_skalierung_der_zeit_aendert_die_wartezeit_in_abfertigungszeiten_nicht():
    """Alle Raten mal c, Zeiten durch c: dieselbe Wartezeit in Abfertigungszeiten (c = 2 ist exakt darstellbar, die Folgen sind dieselben)."""
    w1 = K.lauf((1.0,) * 3, 2.1, K.Regel("periodisch", T=4.0), 9000, 900, 12)
    w2 = K.lauf((2.0,) * 3, 4.2, K.Regel("periodisch", T=2.0), 9000, 900, 12)
    assert w2 * 2 == pytest.approx(w1, rel=1e-12)


def test_gleichstaende_haengen_nicht_von_der_reihenfolge_der_fahrgeschaefte_ab():
    """Vertauschte Fahrgeschäfte (hier die Raten) geben im Mittel dieselbe Wartezeit; die Gleichstände werden zufällig gebrochen, nicht nach Listenplatz."""
    a = K.laeufe((1.4, 0.9, 0.7), 1.8, K.regel_aus_form("fein", 2.0), 10, 25000, 2500, 3000)
    b = K.laeufe((0.7, 1.4, 0.9), 1.8, K.regel_aus_form("fein", 2.0), 10, 25000, 2500, 3000)
    ma, sa = K.mittel_se(a)
    mb, sb = K.mittel_se(b)
    assert abs(ma - mb) <= 4.5 * (sa**2 + sb**2) ** 0.5


def test_zufall_formel_und_beste_aufteilung():
    rng = np.random.default_rng(5)
    for _ in range(25):
        n = int(rng.integers(2, 6))
        mu = np.exp(0.5 * rng.standard_normal(n))
        mu /= mu.mean()
        lam = float(rng.uniform(0.3, 0.9)) * mu.sum()
        p, w = K.best_split(lam, mu)
        assert w <= K.split_wait(K.prop_split(mu), lam, mu) + 1e-9
        gleich = K.split_wait(K.uniform_split(n), lam, mu)
        assert w <= gleich + 1e-9
        assert p.sum() == pytest.approx(1.0) and (p >= 0).all()
    assert K.split_wait(K.uniform_split(4), 2.8, (1.0,) * 4) == pytest.approx(0.7 / 0.3)
    assert K.mm1_wq(0.5, 0.5) == float("inf")


def test_raten_vektor_und_cobham():
    assert K.raten_vektor(4, True) == (1.6, 1.2, 0.8, 0.4)
    assert K.raten_vektor(3, False) == (1.0, 1.0, 1.0)
    assert sum(K.raten_vektor(8, True)) == pytest.approx(8.0)
    for r in (0.1, 0.3, 0.5):
        c = K.cobham(0.9, r)
        assert c["mittel"] == pytest.approx(c["fifo"]) == pytest.approx(9.0)          # Vorrang verschiebt Wartezeit, das Mittel über alle bleibt
        assert c["normal"] / c["fifo"] == pytest.approx(c["faktor_normal"]) == pytest.approx(1 / (1 - r * 0.9))
