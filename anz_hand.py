"""Handbeispiel: zwei Fahrgeschäfte, vier Besucher, alles von Hand nachrechenbar (exakt mit Brüchen).

Hier ist die Fahrzeit fest 1 (nur in diesem Beispiel; die Demo selbst rechnet mit exponentieller Abfertigungszeit). Vier Besucher kommen innerhalb einer Periode
der Tafel kurz hintereinander an; in dieser Zeit fährt niemand ab. Wer an einem Fahrgeschäft mit N Besuchern davor einsteigt, wartet N Zeiteinheiten. Die Tafel zeigt
N + 1 (Abfertigungsrate 1). Verglichen wird die Summe der Wartezeiten der vier Besucher. Alle Zahlen sind Modellannahmen."""

from __future__ import annotations

from fractions import Fraction as F


def summe_wartezeit(N0, regel: str, n_besucher: int = 4, a: F = F(1), rund: int = 0) -> F:
    """Erwartete Summe der Wartezeiten (Brüche, alle Münzfolgen aufgezählt).

    regel 'live': jeder sieht den aktuellen Stand, kleinster angezeigter Wert, Gleichstand je 1/2;
    regel 'eingefroren': alle sehen den Stand zu Beginn (die Tafel ist veraltet); bei rund = q werden Stufen floor((N + 1) / q) angezeigt;
    a: Anteil der Besucher, die der Tafel folgen; die übrigen wählen je 1/2."""
    if regel not in ("live", "eingefroren"):
        raise ValueError(regel)

    def stufe(x: int) -> int:
        return (x + 1) // rund if rund else x + 1

    def wahl(stand) -> dict:
        d = [stufe(stand[0]), stufe(stand[1])]
        if d[0] < d[1]:
            return {0: F(1)}
        if d[1] < d[0]:
            return {1: F(1)}
        return {0: F(1, 2), 1: F(1, 2)}

    def rek(N, i) -> F:
        if i == n_besucher:
            return F(0)
        pw = wahl(N if regel == "live" else N0)
        gesamt = F(0)
        for j in (0, 1):
            p = a * pw.get(j, F(0)) + (1 - a) * F(1, 2)
            if p == 0:
                continue
            N2 = list(N)
            w = N[j]
            N2[j] += 1
            gesamt += p * (w + rek(tuple(N2), i + 1))
        return gesamt

    return rek(tuple(N0), 0)


def beispiele() -> dict:
    """Die vier Handbeispiele A bis D als {Name: Summe der Wartezeiten}."""
    return {
        "A beide leer, veraltet": summe_wartezeit((0, 0), "eingefroren"),
        "A beide leer, live": summe_wartezeit((0, 0), "live"),
        "B Herd, veraltet": summe_wartezeit((0, 1), "eingefroren"),
        "B Herd, Zufall": summe_wartezeit((0, 1), "eingefroren", a=F(0)),
        "B Herd, live": summe_wartezeit((0, 1), "live"),
        "C ein Drittel folgt": summe_wartezeit((0, 1), "eingefroren", a=F(1, 3)),
        "D gerundet, roh veraltet": summe_wartezeit((1, 2), "eingefroren"),
        "D gerundet, auf Stufen von 2": summe_wartezeit((1, 2), "eingefroren", rund=2),
        "D gerundet, live": summe_wartezeit((1, 2), "live"),
    }
