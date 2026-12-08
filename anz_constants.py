"""Konstanten: Regler-Auswahlen, feste Annahmen der Messreihen, Farben, Reiter und Presets.

Alle Raten, Lasten und Aktualisierungsabstände sind Modellannahmen (erfundene Parameter), keine Daten aus Parks. Zeiteinheit: mittlere Abfertigungszeit eines
Fahrgeschäfts mit Rate 1; wer „Minuten“ lesen will, setzt als Annahme eine Abfertigungsdauer ein (Regler im Expander „Wie wir das erreichen“)."""

# --- Regler (Auswahlen; jeder Wert liegt auf dem Raster der gespeicherten Messreihen) ------------------------------------------------------------
N_WAHL = (2, 4, 8)
LAST_WAHL = (0.5, 0.7, 0.8, 0.9)
T_WAHL = (0.0, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 16.0)          # 0 = die Tafel zeigt den aktuellen Stand
A_WAHL = (0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0)  # Anteil der Besucher, die der Tafel folgen
RATEN_WAHL = ("gleich", "ungleich")
DEFAULT_N, DEFAULT_LAST, DEFAULT_T, DEFAULT_A, DEFAULT_FORM, DEFAULT_RATEN = 4, 0.7, 4.0, 1.0, "fein", "gleich"
SEED_MAX, DEFAULT_SEED = 999999, 2026

# Form der Anzeige: Schlüssel -> Beschriftung. q<Breite>: gerundet; verz: laufend um T verzögert; k<Zahl>: Mittel der letzten k Wartezeiten; d2: nur zwei Tafeln.
Q_WAHL = (2.0, 3.0, 4.0, 6.0, 8.0, 12.0)
K_WAHL = (1, 5, 20)
FORMEN = ("fein",) + tuple(f"q{int(q)}" for q in Q_WAHL) + ("verz",) + tuple(f"k{k}" for k in K_WAHL) + ("d2",)
FORM_NAMEN = {
    "fein": "fein (alle Tafeln, ungerundet)",
    **{f"q{int(q)}": f"gerundet auf Stufen von {int(q)}" for q in Q_WAHL},
    "verz": "laufend um T verzögert",
    **{f"k{k}": f"Mittel der letzten {k} Wartezeit{'en' if k > 1 else ''}" for k in K_WAHL},
    "d2": "nur zwei zufällige Tafeln",
}

# --- Reiter -----------------------------------------------------------------------------------------------------------------------------------------
REITER = ("schwelle", "anteil", "gestaltung")
REITER_NAMEN = {"schwelle": "1 · Wann schadet sie?", "anteil": "2 · Wer folgt ihr?", "gestaltung": "3 · Welche Anzeige?"}

# --- gespeicherte Messreihen (tools/messreihe.py) --------------------------------------------------------------------------------------------------
DATEN = {"schwelle": "e1_schwelle.json", "exakt": "e2_exakt.json", "anteil": "e3_anteil.json", "gestaltung": "e4_gestaltung.json", "raster": "e5_raster.json", "streuung": "e6_streuung.json"}
EINSCHWING = 5000                 # die ersten Besucher jedes Laufs zählen nicht (leerer Start)
BAND_FAKTOR = 2.0                 # „schlechter“/„besser“ bei einem Abstand von mehr als diesem Vielfachen des Standardfehlers

# --- Einzellauf in der App --------------------------------------------------------------------------------------------------------------------------
LIVE_LAEUFE, LIVE_KUNDEN, LIVE_EINSCHWING = 4, 30000, 3000
EXAKT_K = 40                      # Kappung der exakten Kette (Zustände je Fahrgeschäft 0..K)

COLOR_ANZEIGE = "#2F6B65"
COLOR_ZUFALL = "#c0504d"
COLOR_ABGESTIMMT = "#4c78a8"
COLOR_LIVE = "#8c8c8c"
COLOR_BAND = "rgba(47,107,101,0.16)"

PRESETS = {
    "Standardfall (Voreinstellung)": {"n": 4, "last": 0.7, "raten": "gleich", "t": 4.0, "a": 1.0, "form": "fein", "seed": DEFAULT_SEED},
    "Gegenfall: wenig Fahrgeschäfte, hohe Last": {"n": 2, "last": 0.9, "raten": "gleich", "t": 4.0, "a": 1.0, "form": "fein", "seed": DEFAULT_SEED},
    "Nur ein kleiner Teil folgt": {"n": 4, "last": 0.8, "raten": "gleich", "t": 8.0, "a": 0.2, "form": "fein", "seed": DEFAULT_SEED},
    "Gröbere Anzeige": {"n": 4, "last": 0.8, "raten": "gleich", "t": 4.0, "a": 1.0, "form": "q6", "seed": DEFAULT_SEED},
    "Nur zwei zufällige Tafeln": {"n": 4, "last": 0.8, "raten": "gleich", "t": 8.0, "a": 1.0, "form": "d2", "seed": DEFAULT_SEED},
    "Ungleiche Fahrgeschäfte": {"n": 4, "last": 0.7, "raten": "ungleich", "t": 3.0, "a": 1.0, "form": "fein", "seed": DEFAULT_SEED},
}
PRESET_REITER = {
    "Standardfall (Voreinstellung)": "schwelle",
    "Gegenfall: wenig Fahrgeschäfte, hohe Last": "schwelle",
    "Nur ein kleiner Teil folgt": "anteil",
    "Gröbere Anzeige": "gestaltung",
    "Nur zwei zufällige Tafeln": "gestaltung",
    "Ungleiche Fahrgeschäfte": "schwelle",
}
PRESET_HELP = {
    "Standardfall (Voreinstellung)": "4 gleiche Fahrgeschäfte, Last 70 %, die Tafel wird alle 4 Abfertigungszeiten gesetzt, alle Besucher folgen ihr (Modellannahmen).",
    "Gegenfall: wenig Fahrgeschäfte, hohe Last": "2 Fahrgeschäfte, Last 90 %: hier verträgt die Tafel ein langes Alter viel besser als bei 4 oder 8 Fahrgeschäften.",
    "Nur ein kleiner Teil folgt": "4 Fahrgeschäfte, Last 80 %, Tafel alle 8 Abfertigungszeiten gesetzt; nur 20 % der Besucher folgen ihr (Reiter 2).",
    "Gröbere Anzeige": "4 Fahrgeschäfte, Last 80 %, die Tafel zeigt nur Stufen von 6 statt jeder einzelnen Zahl (Reiter 3).",
    "Nur zwei zufällige Tafeln": "4 Fahrgeschäfte, Last 80 %, Tafel alle 8 Abfertigungszeiten gesetzt; jeder Besucher sieht nur zwei zufällig gewählte Tafeln (Reiter 3).",
    "Ungleiche Fahrgeschäfte": "4 Fahrgeschäfte mit den Raten 1,6; 1,2; 0,8; 0,4 (gleichverteilter Zufall ist hier nicht mehr stabil), Last 70 %.",
}
