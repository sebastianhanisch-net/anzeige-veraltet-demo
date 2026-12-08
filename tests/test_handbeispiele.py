"""Handbeispiele A bis D (zwei Fahrgeschäfte, vier Besucher, feste Fahrzeit 1) gegen die Rechnung von Hand mit Binomialgewichten (kein Code der Demo).

Die Aufzählung aller Münzfolgen steht in `anz_hand.py`; hier steht die Handrechnung dazu. Die Wartezeit eines Besuchers am Fahrgeschäft mit N Besuchern davor ist N."""

from fractions import Fraction as F
from math import comb

import pytest

import anz_hand as H


def _binomial_summe(p, S):
    """Erwartung von S[k] bei k ~ Binomial(4; p)."""
    return sum(comb(4, k) * p**k * (1 - p) ** (4 - k) * S[k] for k in range(5))


def test_A_beide_leer():
    # k Besucher an Fahrgeschäft 1: Summe der Wartezeiten k(k-1)/2 + (4-k)(3-k)/2 = 6, 3, 2, 3, 6 für k = 0..4; Gewichte 1, 4, 6, 4, 1 (je /16)
    S = [k * (k - 1) // 2 + (4 - k) * (3 - k) // 2 for k in range(5)]
    assert S == [6, 3, 2, 3, 6]
    assert H.summe_wartezeit((0, 0), "eingefroren") == _binomial_summe(F(1, 2), S) == F(48, 16) == 3
    assert H.summe_wartezeit((0, 0), "live") == 2             # abwechselnd: 0 + 1 an jedem Fahrgeschäft


def test_B_herd_zufall_und_live():
    S = [k * (k - 1) // 2 + (4 - k) + (4 - k) * (3 - k) // 2 for k in range(5)]     # Fahrgeschäft 2 hat einen Besucher: j = 4 - k warten je 1, 2, ...
    assert S == [10, 6, 4, 4, 6]
    assert H.summe_wartezeit((0, 1), "eingefroren") == 0 + 1 + 2 + 3 == 6               # alle vier gehen zum leeren Fahrgeschäft 1
    assert H.summe_wartezeit((0, 1), "eingefroren", a=F(0)) == _binomial_summe(F(1, 2), S) == 5
    assert H.summe_wartezeit((0, 1), "live") == 0 + 1 + 1 + 2 == 4
    b = H.beispiele()
    assert b["B Herd, live"] < b["B Herd, Zufall"] < b["B Herd, veraltet"]               # live 4 < Zufall 5 < veraltete Tafel 6


def test_C_ein_drittel_folgt_der_veralteten_tafel():
    S = [10, 6, 4, 4, 6]
    p = (1 + F(1, 3)) / 2                                      # Wahrscheinlichkeit für Fahrgeschäft 1: a + (1 - a) / 2 = 2/3
    assert p == F(2, 3)
    assert H.summe_wartezeit((0, 1), "eingefroren", a=F(1, 3)) == _binomial_summe(p, S) == F(10 + 48 + 96 + 128 + 96, 81) == F(14, 3)


def test_C_das_beste_a_liegt_im_inneren_und_bei_einem_drittel():
    S = [10, 6, 4, 4, 6]
    werte = [(_binomial_summe((1 + F(i, 60)) / 2, S), F(i, 60)) for i in range(61)]
    beste = min(werte)
    assert beste[1] == F(1, 3) and beste[0] == F(14, 3)
    assert werte[0][0] == 5 and werte[60][0] == 6 and beste[0] < 5 < 6


def test_C_stimmt_fuer_jedes_a_mit_der_binomialformel_ueberein():
    S = [10, 6, 4, 4, 6]
    for a in (F(0), F(1, 10), F(1, 4), F(1, 2), F(3, 4), F(1)):
        assert H.summe_wartezeit((0, 1), "eingefroren", a=a) == _binomial_summe((1 + a) / 2, S)


def test_D_gerundete_tafel():
    S = [k * (k + 1) // 2 + 2 * (4 - k) + (4 - k) * (3 - k) // 2 for k in range(5)]    # Fahrgeschäft 1 hat einen Besucher, Fahrgeschäft 2 zwei
    assert S == [14, 10, 8, 8, 10]
    assert H.summe_wartezeit((1, 2), "eingefroren") == 1 + 2 + 3 + 4 == 10               # ungerundet: alle vier zu Fahrgeschäft 1
    assert H.summe_wartezeit((1, 2), "eingefroren", rund=2) == _binomial_summe(F(1, 2), S) == 9      # Stufen 1 und 1: Gleichstand, Münzwurf
    assert H.summe_wartezeit((1, 2), "live") == 1 + 2 + 2 + 3 == 8


def test_ungueltige_regel():
    with pytest.raises(ValueError):
        H.summe_wartezeit((0, 0), "gestern")
