"""Texte der App, die auch in der README stehen (ein Test vergleicht beide Fassungen). Alle Zahlen sind Modellannahmen, keine Park- oder Marktdaten."""

EINLEITUNG = """
Am Fahrgeschäft hängt eine **Wartezeit-Tafel**, die nur alle **T Abfertigungszeiten** neu gesetzt wird; Besucher wählen das Fahrgeschäft mit der kleinsten angezeigten
Zeit. Die Demo fragt in einem erfundenen Park, **wann das schadet**: ab welchem Alter die Tafel schlechter ist als blindes Wählen, **wie viele Besucher** ihr folgen
dürfen und ob eine **gröbere oder auf zwei Tafeln beschränkte** Anzeige das Alter besser verträgt. Ein verwandtes Modell untersucht Mitzenmacher für Lastanzeigen von Servern (periodisch oder verzögert veraltete Lastinformation, im Grenzfall unendlich vieler Server und in Simulationen mit 8 und 100 Servern);
die Demo rechnet nur n = 2, 4, 8 mit den genannten Annahmen und erzählt sie mit Fahrgeschäften. Alle Zahlen sind Modellannahmen (Poisson-Ankünfte, exponentielle Abfertigung, erfundene Raten), **keine Aussage über reale Parks**;
Anwendungsbeispiel, keine Beratung. Weiter unten stehen die Expander **🔧 Wie wir das erreichen**, **🚧 Annahmen, Grenzen und bekannte Probleme** und **📐 Mathematische Formulierung**. Wer zuerst ohne Fachbegriffe lesen will, öffnet **💬 In einfachen Worten**.
"""

REITER_FRAGEN = {
    "schwelle": "Ab welchem Alter T ist die Tafel schlechter als blindes Wählen, und hängt das an der Zahl der Fahrgeschäfte und an der Last?",
    "anteil": "Wie viele Besucher dürfen einer alten Tafel folgen, und hilft ein kleiner Anteil mehr als alle?",
    "gestaltung": "Verträgt eine gröbere, verzögerte, aus Wartezeiten gebildete oder auf zwei Tafeln beschränkte Anzeige das Alter besser als die feine?",
}

FORM_ERKLAERUNG = {
    "fein": "Die Tafel zeigt (N + 1) / μ je Fahrgeschäft, jeder Besucher sieht alle Tafeln; Gleichstand wird zufällig gebrochen.",
    "q": "Die Zahl wird auf Stufen der Breite q abgerundet (floor): gleiche Stufe heißt Gleichstand, und bei Gleichstand wählt der Besucher zufällig.",
    "verz": "Jeder Besucher sieht den Stand von vor T Abfertigungszeiten (laufend verzögert) statt eines alle T gesetzten Standes.",
    "k": "Die Tafel zeigt das Mittel der Wartezeiten der letzten k Besucher, die am Fahrgeschäft eingestiegen sind; ein leeres Fahrgeschäft zeigt 0. T wirkt hier nicht.",
    "d2": "Jeder Besucher sieht nur zwei zufällig gewählte Tafeln (verschiedene) und wählt die kleinere (Mitzenmacher: „zwei Wahlmöglichkeiten“).",
}

FORM_TABELLE = """
| Form | Was die Tafel zeigt | Was sich gegenüber der feinen Tafel ändert |
|---|---|---|
| fein | (N + 1) / μ, alle T neu gesetzt | nichts: das ist der Ausgangspunkt |
| gerundet auf Stufen von q | die Stufe ⌊(N + 1) / (q μ)⌋ | Gleichstände, bei denen zufällig gewählt wird |
| laufend um T verzögert | der Stand von vor T Abfertigungszeiten | im Mittel um T alt statt um T / 2 |
| Mittel der letzten k Wartezeiten | Mittel der letzten k Einstiege, leer = 0 | Zahl aus der Vergangenheit, bei großem k sehr alt |
| nur zwei zufällige Tafeln | (N + 1) / μ an zwei zufällig gewählten Fahrgeschäften | der Besucher sieht nicht das kürzeste von allen |
"""

ASSUMPTIONS_MARKDOWN = """
**Modell:** n Fahrgeschäfte mit je einer Abfertigung (Rate μ, exponentielle Abfertigungszeit), Besucher kommen als Poisson-Strom und stellen sich in genau einer Schlange an
(FIFO). Die Tafel zeigt (N + 1) / μ. Ein Anteil a der Besucher folgt der Tafel und wählt die kleinste Zahl (Gleichstand zufällig), die übrigen wählen gleichverteilt.
Die Tafel wird für alle Fahrgeschäfte zugleich zu den Zeiten T, 2T, ... gesetzt.

**Zeit und Zählung:** Zeiteinheit ist die mittlere Abfertigungszeit eines Fahrgeschäfts mit Rate 1; „Minuten“ gibt es nur als Annahme im Tab „Einheiten“. Gezählt wird die
mittlere Wartezeit von der Ankunft bis zum Einstieg, ohne Fahrt; die Gesamtzeit wäre diese Zeit plus 1 / μ.

**Nicht im Modell:** Gehzeit zwischen Entscheidung und Einreihen, Abbruch oder Rückkehr der Besucher, mehrere Abfertigungen oder Zugbetrieb je Fahrgeschäft,
zufällige oder je Fahrgeschäft verschiedene Aktualisierungsabstände, ein Wechsel nach dem Einreihen. Besucher folgen entweder der Tafel oder wählen blind; ein Lernen
aus früheren Besuchen gibt es nicht. Alle Raten, Lasten und Abstände sind erfunden: Die Demo sagt nichts über Zahlen realer Parks, Betreiber oder Tafeln.
"""

PROBLEME_MARKDOWN = """
- **Die Messreihen gelten für ihr Szenario.** Reiter 1 liegt für gleiche Raten, n = 2, 4, 8 und Last 50 bis 90 % vor (ungleiche Raten nur für n = 4, Last 70 und 80 %; die Messreihe enthält zusätzlich Last 60 %, im Regler nicht wählbar), die Reiter 2 und 3
  für n = 4 (Zwei Tafeln auch n = 8) und Last 80 % (die Tafel aus den letzten k Wartezeiten bei Last 70 und 90 %). Ihr eigenes Szenario misst der Einzellauf unten, mit wenigen Läufen und größerem Messfehler.
- **Der Zufall als Gegner.** Der gleichverteilte Zufall ist bei ungleichen Raten oft nicht stabil: dann steht „instabil“. Der strengste Gegner ohne Zustandsinformation ist die beste feste Aufteilung; beide stehen immer da.
- **Der beste Anteil a\\* ist ein Rückblick-Optimum**, kein Verhalten von Besuchern: Er wurde auf anderen Zufalls-Seeds gewählt als bewertet, sagt aber nicht, wie viele Besucher
  tatsächlich der Tafel folgen.
- **Streuung der Simulation.** Die Standardfehler der Tabellen gelten für die Läufe der Messreihe (unabhängige Zufalls-Seeds). Beim Abgleich mit der exakten Kette (n = 2, vier Fälle, je 24 Gruppen
  aus 6 Läufen zu 25 000 Besuchern) lag die Standardabweichung der z-Werte zwischen 0,86 und 1,11, der Mittelwert der z-Werte zwischen 0,01 und 0,17. Bei 6 Läufen je Gruppe wären bei korrekten Standardfehlern etwa 1,3 zu erwarten; einen Hinweis auf zu kleine Standardfehler gibt es in diesen vier Fällen nicht, sie sind eher etwas zu groß. Alle vier Mittelwerte lagen aber über dem exakten Wert (relativ +0,07 bis +0,41 %, Standardfehler 0,23 bis 0,41 %): eine kleine Verzerrung nach oben von etwa 1 bis 1,2 % lässt sich damit nicht ausschließen.
  Für n = 4 und 8 gibt es keine exakte Kette, dort gilt diese Prüfung nicht. Neben jeder Simulationszahl steht das Band (zwei Standardfehler).
- **Nicht gemessen:** die exakte Kette für n > 2 und, in den gespeicherten Messreihen, für n = 2 bei Last 90 % (der Einzellauf rechnet sie dort mit ausgewiesener Kappungsmasse); zufällige Aktualisierungsabstände; Gehzeiten; mehrere Abfertigungen je Fahrgeschäft; Wahlregeln, die das Alter
  der Angabe und die Ankunftsrate einrechnen (load interpretation, Dahlin); die Frage, ob die Länge der Schlange über die Zeit schwingt.
- **Plattform:** Die Gleichverteilten des Zufalls (SplitMix64) sind auf jeder Plattform bitgleich, die Exponentialzahlen laufen über `np.log` (letzte Binärstelle plattformabhängig). Nachgerechnete Messreihen werden deshalb im Band verglichen.
- **Im echten Browser nicht geprüft:** Dieser Stand wurde mit AppTest geprüft, nicht mit Mausklicks im Browser.
"""
