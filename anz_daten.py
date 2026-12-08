"""Gespeicherte Messreihen (data/*.json, erzeugt von tools/messreihe.py): laden und Zeilen heraussuchen. Die App rechnet diese Tabellen nicht neu."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import anz_constants as C

HIER = Path(__file__).resolve().parent
DATA = HIER / "data"


@lru_cache(maxsize=None)
def laden(name: str) -> dict:
    """JSON-Datei zum Abschnitt `name` (Schlüssel von C.DATEN)."""
    return json.loads((DATA / C.DATEN[name]).read_text(encoding="utf-8"))


def schwelle_zelle(n: int, last: float) -> dict | None:
    for z in laden("schwelle")["zellen"]:
        if z["n"] == n and abs(z["last"] - last) < 1e-9:
            return z
    return None


def naechster_wert(gemessen, T: float) -> float:
    """Der gemessene Wert, der T am nächsten liegt (bei gleichem Abstand der größere): die Reiter 2 und 3 sind nur für einige T gemessen."""
    return min(gemessen, key=lambda g: (abs(g - T), -g))


def ungleich_zeile(last: float) -> dict | None:
    for z in laden("raster")["ungleich"]:
        if abs(z["last"] - last) < 1e-9:
            return z
    return None
