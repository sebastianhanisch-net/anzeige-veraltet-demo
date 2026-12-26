# Wann schadet die Wartezeit-Anzeige? – Streamlit-Demo

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Eine **Wartezeit-Tafel am Fahrgeschäft**, die nur alle T Abfertigungszeiten neu gesetzt wird: Besucher
wählen das Fahrgeschäft mit der kleinsten angezeigten Zeit. Die Demo fragt in einem erfundenen Park (Modell, keine Parkdaten), **wann das schadet**, **wie viele Besucher** der Tafel folgen
dürfen und ob eine **gröbere oder auf zwei Tafeln beschränkte** Anzeige das Alter besser verträgt. Ein verwandtes Modell untersucht Mitzenmacher für Lastanzeigen von Servern (periodisch oder verzögert veraltete Lastinformation, im Grenzfall unendlich vieler Server und in Simulationen mit 8 und 100 Servern); die Demo rechnet nur n = 2, 4, 8 mit den
genannten Annahmen und erzählt sie mit Fahrgeschäften. Anwendungsbeispiel, keine Beratung.

**[→ Demo live ausprobieren](https://sebastianhanisch-anzeige-veraltet-demo.streamlit.app/)**

Die Heimat der Demo ist die Themenseite „Freizeit & Veranstaltungen“ der Website; ausführlich erklärt wird sie auf [anzeige-veraltet-erklaert.html](https://sebastianhanisch.net/anzeige-veraltet-erklaert.html).

## Warum dieses Problem

Eine Tafel mit der Wartezeit ist nützlich, solange sie stimmt. Ist sie älter, laufen alle Besucher, die der Tafel folgen, zugleich zum Fahrgeschäft, das auf der Tafel am kürzesten aussah (bei Gleichstand verteilt sich der Zulauf), und bauen dort die lange
Schlange, die die Tafel nicht gezeigt hat. Die Kernfrage: **Ab welchem Alter der Tafel wartet man mit ihr länger als ohne sie, und was hilft dann?**

## Modell

Der folgende Absatz steht wortgleich im Expander „Annahmen, Grenzen und bekannte Probleme“ der App (ein Test vergleicht beide). Formeln im 📐-Expander. Alle Raten, Lasten und Abstände sind erfunden.

<!-- ANNAHMEN-ANFANG -->
**Modell:** n Fahrgeschäfte mit je einer Abfertigung (Rate μ, exponentielle Abfertigungszeit), Besucher kommen als Poisson-Strom und stellen sich in genau einer Schlange an
(FIFO). Die Tafel zeigt (N + 1) / μ. Ein Anteil a der Besucher folgt der Tafel und wählt die kleinste Zahl (Gleichstand zufällig), die übrigen wählen gleichverteilt.
Die Tafel wird für alle Fahrgeschäfte zugleich zu den Zeiten T, 2T, ... gesetzt.

**Zeit und Zählung:** Zeiteinheit ist die mittlere Abfertigungszeit eines Fahrgeschäfts mit Rate 1; „Minuten“ gibt es nur als Annahme im Tab „Einheiten“. Gezählt wird die
mittlere Wartezeit von der Ankunft bis zum Einstieg, ohne Fahrt; die Gesamtzeit wäre diese Zeit plus 1 / μ.

**Nicht im Modell:** Gehzeit zwischen Entscheidung und Einreihen, Abbruch oder Rückkehr der Besucher, mehrere Abfertigungen oder Zugbetrieb je Fahrgeschäft,
zufällige oder je Fahrgeschäft verschiedene Aktualisierungsabstände, ein Wechsel nach dem Einreihen. Besucher folgen entweder der Tafel oder wählen blind; ein Lernen
aus früheren Besuchen gibt es nicht. Alle Raten, Lasten und Abstände sind erfunden: Die Demo sagt nichts über Zahlen realer Parks, Betreiber oder Tafeln.
<!-- ANNAHMEN-ENDE -->

## Methodik

Drei unabhängige Rechenwege, keiner schreibt den anderen ab:

1. **Formeln:** gleichverteilter Zufall (M/M/1 je Fahrgeschäft), Zufall nach Raten und beste feste Aufteilung (konvexe Optimierung mit SLSQP, kein Zufall nötig).
2. **Exakte Kette für n = 2** (Zustand (N₁, N₂), bei K = 40 gekappt, Kappungsmasse wird ausgewiesen): Uniformisierung mit Poisson-Reihe; die Tests rechnen sie zusätzlich über die
   Matrixexponentialfunktion einer Blockmatrix (scipy) und mit einem ereignisgesteuerten Simulator nach.
3. **Kundenweise Simulation** (Lindley-Rekursion je Besucher, Bestand zum Anzeigezeitpunkt aus Zeigern auf die Abfahrtsfolgen) mit eigenem Zufallsgenerator (SplitMix64, vektorisiert).

Wo Tafel und Zufall beide simuliert werden, wird **gepaart** verglichen (gleiche Zufallszahlen); gegen Formeln (gleichverteilter Zufall, beste feste Aufteilung) steht der Standardfehler der Tafel allein.
Beim besten Anteil a\* steht die Auswahl auf anderen Zufalls-Seeds als die Bewertung; die Stufe q der Rundung ist auf denselben Läufen gewählt, auf denen sie bewertet wird;
a\* ist ein Rückblick-Optimum, kein Verhalten von Besuchern. Als „besser“ oder „schlechter“ gilt ein Abstand von mehr als zwei Standardfehlern. Gegner sind **die beste feste Aufteilung** (der strengste Gegner ohne Zustandsinformation) und der
gleichverteilte Zufall; bei ungleichen Raten ist der gleichverteilte Zufall oft instabil (Strohmann), dann steht „instabil“ statt einer Zahl.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen stehen in `data/*.json` (erzeugt von `tools/messreihe.py`, geprüft mit `--check`) und werden in `tests/test_claims.py` über dieselben Auswertungsfunktionen wie in der App nachgerechnet.
Zähleinheit: mittlere Wartezeit bis Einstieg in Abfertigungszeiten; Modell mit den oben genannten Annahmen; „Läufe“ sind unabhängige Zufalls-Seeds.

| Frage | Befund | Voraussetzung |
|---|---|---|
| Ab wann schadet die Tafel? | 4 Fahrgeschäfte, Last 70 %: aktuelle Tafel 0,51, bei T = 2 1,66, bei T = 4 2,76, gleichverteilter Zufall 2,33; schlechter als Zufall ab T ≈ 3,2 | gleiche Raten, alle Besucher folgen, 12 Läufe zu 100.000 Besuchern; T\* linear zwischen den Gitterwerten T = 3 und 4 interpoliert |
| Hängt das an n und Last? | T\* (gleiche Raten, Last 50 / 70 / 80 / 90 %): n = 2: 3,9 / 5,0 / 6,6 / 11,3; n = 4: 3,0 / 3,2 / 3,9 / 6,2; n = 8: 3,3 / 2,7 / 2,8 / 3,8 | wie oben, n = 8 mit 80.000 Besuchern je Lauf; Gitter T = 0, 1, 2, 3, 4, 6, 8, 12, 16; die Schwellen streuen durch den Standardfehler um 0,02 bis 0,07, nur bei n = 2 und Last 90 % um etwa 0,23 (Parametric Bootstrap), dort kommt der Interpolationsfehler über das Gitterintervall 8 bis 12 hinzu: die Nachkommastelle von 11,3 ist nicht gesichert |
| Stimmt die Simulation? | Exakte Kette n = 2: T\* = 3,88 (Last 50 %) und 5,00 (Last 70 %), Simulation 3,88 und 5,00 (Streuung der simulierten Schwelle etwa 0,03 beziehungsweise 0,04, belegt ist die Übereinstimmung also auf etwa ± 0,05); Abgleich der Mittelwerte in vier n = 2-Fällen (je 24 Gruppen zu 6 Läufen zu 25.000 Besuchern): Standardabweichung der z-Werte 0,86 bis 1,11 (bei 6 Läufen je Gruppe wären bei korrekten Standardfehlern etwa 1,3 zu erwarten: die Standardfehler sind eher etwas zu groß als zu klein), alle vier Mittelwerte über dem exakten Wert (relativ +0,07 bis +0,41 %, Standardfehler 0,23 bis 0,41 %) | Kappungsmasse in den neun Vergleichsfällen höchstens 3·10⁻⁸, in der Tabelle der Teilnutzung höchstens 3·10⁻⁵; in den gespeicherten Messreihen keine exakte Kette für n > 2 und für Last 90 % (der Einzellauf der App rechnet sie bei n = 2 auch bei Last 90 % und weist die Kappungsmasse aus); eine Verzerrung nach oben von etwa 1 bis 1,2 % lässt sich nicht ausschließen |
| Hilft ein kleiner Nutzeranteil? | 4 Fahrgeschäfte, Last 80 %, T = 8: alle folgen 7,18, ein Anteil von 20 % 3,18, gleichverteilter Zufall 4,02; mit dem im Rückblick besten Anteil ist die Tafel bei T = 2, 4, 8, 16 jeweils besser als Zufall (a\* etwa 50 / 30 / 20 / 10 %; flaches Optimum, benachbarte Gitterwerte kaum unterscheidbar), bei a = 100 % ab T = 4 nicht besser (bei T = 4 ohne erkennbaren Unterschied, ab T = 8 schlechter) | 12 Läufe zu 100.000 Besuchern; a\* auf getrennten Zufalls-Seeds gewählt; Gegenfall: bei aktueller Tafel ist a = 100 % am besten (0,95 gegen 2,04 bei 25 %) |
| Hilft eine gröbere Tafel? | 4 Fahrgeschäfte, Last 80 %, T = 4: ungerundet 4,07, auf Stufen von 6 gerundet 2,48 (beste der sechs gemessenen Stufen, auf denselben Läufen gewählt), gleichverteilter Zufall 4,05 (Simulation) | a = 100 %; Rundung macht Gleichstände, bei Gleichstand wird zufällig gewählt; Gegenfall: bei aktueller Tafel ist jede Rundung schlechter (0,96 ungerundet, 2,54 bei Stufen von 8) |
| Laufend verzögert oder alle T gesetzt? | Verzögerung beziehungsweise T = 4: laufend verzögert 5,07, alle T gesetzt 4,07 | 4 Fahrgeschäfte, Last 80 %; Zahl der Wartenden zeitlich nicht gemessen |
| Tafel aus den letzten k Wartezeiten? | Last 90 %: k = 1 4,51, k = 5 5,98, k = 20 10,94 gegen gleichverteilten Zufall 9,00 (Formel); Last 70 %: 1,37 / 1,28 / 1,31 gegen 2,33 | 4 Fahrgeschäfte, ein leeres Fahrgeschäft zeigt 0; Standardfehler bei k = 20, Last 90 %: 0,21 |
| Nur zwei zufällige Tafeln? | 4 Fahrgeschäfte, Last 80 %: bei T = 8 3,19 gegen 7,15 mit allen Tafeln; bei aktueller Tafel schlechter (1,34 gegen 0,96); so schlecht wie Zufall zwischen T = 8 und 16 (bei 4 und bei 8 Fahrgeschäften) | Last 90 %: bis T = 16 besser als Zufall; keine feinere Messung zwischen den Gitterwerten |
| Wie häufig in Zufallsinstanzen? | 120 Zufallsinstanzen (2 bis 6 Fahrgeschäfte): bei T = 4 ist die Tafel in 88 von 120 schlechter als die beste feste Aufteilung und in 35 von 76 schlechter als gleichverteilter Zufall (dort stabil) | Erzeuger: Raten exp(σ z) mit Mittel 1, σ ∈ {0; 0,25; 0,5; 0,75}, Last gleichverteilt zwischen 0,4 und 0,95; je Instanz 6 Läufe zu 40.000 Besuchern; „schlechter“ heißt ein Abstand über zwei Standardfehler bei nur 6 Läufen je Instanz; **hängt an der Mischung der Instanzen** |
| Ist der gleichverteilte Zufall ein fairer Gegner? | Instabil in 43.753 von 100.000 Instanzen des Erzeugers (σ = 0: 0, σ = 0,25: 8.076 von 24.904, σ = 0,5: 15.819 von 25.101, σ = 0,75: 19.858 von 25.090) | nur Formel, keine Simulation |
| Ungleiche Raten (1,6; 1,2; 0,8; 0,4)? | Last 70 %: gleichverteilter Zufall instabil, Zufall nach Raten 2,33, beste feste Aufteilung 2,12; die Tafel wird gegen die beste feste Aufteilung ab T ≈ 2,2 schlechter | 12 Läufe zu 100.000 Besuchern; Last 60 %: ab T ≈ 1,8, Last 80 %: ab T ≈ 2,9 (Last 60 % ist im Regler der App nicht wählbar, die Zahl steht nur hier und in der Messreihe) |

Nicht gemessen, aber im Expander „Verwandtes“ als Absatz: **virtuelle Schlange** (nur Formeln: bei einer Abfertigung und Last 90 % warten Besucher ohne Vorrang bei einem Vorrang-Anteil von 10 / 20 / 30 / 50 %
das 1,10- / 1,22- / 1,37- / 1,82-fache; das Mittel über alle bleibt 9,00; eine starre Freihaltung war auf einem Raster von 1.330 Kombinationen, von denen 377 stabil waren, nie für beide Gruppen
besser als Vorrang) und **Tagesroute** (nur Verweis, nicht gebaut).

## Ehrliche Grenzen

* **Alle Zahlen sind Modellzahlen.** Poisson-Ankünfte, exponentielle Abfertigung, eine Abfertigung je Fahrgeschäft, keine Gehzeit, kein Abbruch, kein Lernen der Besucher. Aussagen über reale Parks, Betreiber
  oder Tafeln macht die Demo nicht; sie schätzt keine Parkdaten und gibt keine Empfehlung für den Betrieb.
* **Die Messreihen gelten für ihr Gitter** (n = 2, 4, 8; Last 50 bis 90 %; Reiter 2 und 3 für 4 Fahrgeschäfte und Last 80 %, einzelne Zeilen für Last 70 und 90 %). Der Einzellauf in der App misst das eigene Szenario mit
  4 Läufen zu 30.000 Besuchern und hat einen größeren Messfehler.
* **Die Schwelle T\* ist interpoliert** (linear zwischen Gitterwerten); die App nennt das Intervall mit.
* **Rasterzahlen hängen am Erzeuger der Instanzen:** 35 von 76 bei T = 4 ist keine allgemeine Zahl; bei σ = 0 waren es 17 von 30, bei σ = 0,75 2 von 8.
* **Der beste Anteil a\*** ist ein Rückblick-Optimum; wie viele Besucher einer Tafel tatsächlich folgen, ist offen.
* **Nicht gemessen:** exakte Kette für n > 2 und, in den gespeicherten Messreihen, für n = 2 bei Last 90 % (der Einzellauf rechnet sie dort mit ausgewiesener Kappungsmasse); zufällige Aktualisierungsabstände; je Fahrgeschäft verschiedener Takt; mehrere Abfertigungen je Fahrgeschäft; Gehzeit; Abbruch und Rückkehr;
  Wahlregeln, die das Alter der Angabe und die Ankunftsrate einrechnen (load interpretation, Dahlin); Schwingungen der Schlangenlänge.
* **Plattform:** Die Gleichverteilten des Zufalls (SplitMix64) sind auf jeder Plattform bitgleich, die Exponentialzahlen laufen über `np.log` (letzte Binärstelle plattformabhängig); nachgerechnete Messreihen werden im Band verglichen.
* **Im echten Browser nicht geprüft** (nur AppTest); die Tests sind unter Linux (Python 3.12, frische Installation) grün, für andere Bibliotheksstände nicht geprüft.

## Verifikation

* **Orakel** (`tests/test_oracle_wartezeit.py`): exakte Kette gegen die M/M/1-Formel, gegen die Matrixexponentialfunktion einer Blockmatrix, gegen einen ereignisgesteuerten Simulator (Satz von Little)
  und gegen Werte der Vormessung; kundenweise Simulation gegen die exakte Kette mit mehreren Zufalls-Seeds im Band; Grenzfälle (T → 0, a = 0, d = n, sehr grobe Rundung); Eigenschaften (Permutation, Skalierung, Monotonie, beste feste Aufteilung nie schlechter).
* **Handbeispiele** (`tests/test_handbeispiele.py`, `anz_hand.py`): vier Besucher und zwei Fahrgeschäfte mit fester Fahrzeit, alle Münzfolgen mit `fractions` aufgezählt: aktuelle Tafel 4, Zufall 5, eingefrorene Tafel 6.
* **Verdikte, Presets, Randfälle, Oberfläche:** reine Funktionen für jedes Verdikt; Presets innerhalb der Reglergrenzen; AppTest für jeden Button, jeden Regler an beiden Rändern, jeden Reiter, jede Form; Layout und Footer.
* **Messreihen** (`tests/test_messreihen.py`): Struktur der gefrorenen Daten und Nachrechnen einzelner Zellen im Band; vollständig mit `tools/messreihe.py --check` (etwa eine Viertelstunde).
* **Aussagen** (`tests/test_claims.py`): jede Zahl dieses README gegen die Daten, der Annahmen-Absatz gleich dem der App.
* **Tests:** insgesamt 154 Tests (davon 37 Orakel-Tests in `tests/test_oracle_wartezeit.py` und 7 Handbeispiele in `tests/test_handbeispiele.py`); alle grün, rund 42 s mit zwei Prozessen (`-n 2`, am 7.12.2026 gemessen; die Laufzeit hängt vom Rechner).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `anz_constants.py` | Regler-Auswahlen, feste Annahmen, Farben, Presets |
| `anz_core.py` | Formeln, Zufallsströme, kundenweise Simulation, exakte Kette n = 2 |
| `anz_daten.py` | Laden der gefrorenen Messreihen |
| `anz_evaluation.py` | Verdikte als reine Funktionen, Einzellauf |
| `anz_hand.py` | Handbeispiele mit `fractions` |
| `anz_layout.py` | Fester Kopf (Stylesheet) |
| `anz_presets.py` | Permalink, Presets in der Seitenleiste, Zufalls-Seed-Button |
| `anz_rng.py` | SplitMix64 (unveränderte Vorlage) |
| `anz_texts.py` | Texte der App, die auch hier stehen |
| `anz_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `app.py` | Streamlit-App mit drei Reitern |
| `data/e1_schwelle.json` bis `e6_streuung.json` | gefrorene Messreihen |
| `tools/messreihe.py` | Generator der Messreihen (`--only`, `--check`) |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit-Bibliotheken (ungepinnt), Laufzeit plus pytest |
| `tests/` | Orakel, Handbeispiele, Verdikte, Presets, Randfälle, Messreihen, Aussagen, AppTest, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

* **Eine Kulisse zum Umschalten (Fahrgeschäft oder Server):** nur ein Satz und die Wörter „Schlange“, „Anzeige“, „Abfertigung“.
* **Virtuelle Schlange und Tagesroute als Reiter:** nur als Absatz mit Verweis (`priority-queue-demo`, `gewinn-touren-demo`, `time-dependent-demo`); die virtuelle Schlange hat keine Information im Spiel, die Tagesroute bräuchte ein anderes Modell.
* **Wahlregeln, die das Alter der Angabe einrechnen (Dahlin), exakte Kette für n > 2, zufällige Aktualisierungsabstände:** nicht gemessen.
* **Nachbarn mit anderem Schwerpunkt:** `power-of-d-demo` (Wahl nach Länge von d Schlangen, Auskunft sofort und exakt), `nash-demo` und `sitzplatz-demo` (Herdenverhalten bei aktueller Anzeige, Anteil Mitwissender),
  `schlangenwahl-demo` und `schlangenwahl-spieler-demo` (Länge zeigen, aktuell, eine Kasse), `bunching-demo` (Selbstverstärkung durch Last), `meldeverzug-demo` (Verzögerung im Lager), `priority-queue-demo`
  (Vorrang bei einer Abfertigung). Hier neu: die Verzögerung der Anzeige in einer stochastischen Schlange mit Wahl, Teilnutzung, Rundung und zwei Tafeln bei kleinem n; „Herdenverhalten“ als solches ist nicht neu.

## Quellen

Modell, Herkunft genannt, Formeln selbst hergeleitet; die Schwelle T\* ist eigene Messung, kein Literaturwert.

* Mitzenmacher, M. (2000): How useful is old information? IEEE Transactions on Parallel and Distributed Systems 11(1), 6–20 (gelesen: Vorabfassung des Autors). Lastanzeigen von Servern, periodisch oder verzögert aktualisiert; Grenzfall unendlich vieler Server und Simulationen mit 8 und 100 Servern. Die Wahl unter zwei zufällig gezogenen Servern bleibt dort über einen weiten Bereich des Alters wirksam, während die scheinbar kürzeste Schlange schaden kann.
* Dahlin, M. (2000): Interpreting stale load information. IEEE Transactions on Parallel and Distributed Systems 11(10), 1033–1047 (gelesen: [Fassung des Autors](https://www.cs.utexas.edu/~dahlin/papers/tpds-loadBalance00.pdf), Einleitung, Verwandtes, Modelle und Schluss). Wahlregeln, die Lastauskunft, ihr Alter und die Ankunftsrate einrechnen; eine zu niedrig geschätzte Ankunftsrate kann die Leistung stark verschlechtern.
* Pender, J.; Rand, R. H.; Wesson, E.: Managing information in queues: the impact of giving delayed information to customers. [arXiv:1610.01972](https://arxiv.org/abs/1610.01972) (gelesen: Einleitung, erstes Modell und Schluss). Fluidmodelle mit zwei Schlangen; verzögerte Auskunft kann Schwingungen erzeugen.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und SciPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zum Thema: [Freizeit und Veranstaltungen](https://sebastianhanisch.net/freizeit-veranstaltungen.html).
