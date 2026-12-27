# Rückwärts: Gibt es einen Vorgänger? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-vorgaenger-demo.streamlit.app/)**

Stück der Linie **Zellularautomaten** in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Vorwärts ist Conway's Game of Life (Regel B3/S23, Moore-Nachbarschaft, synchron) auf dem n×n-Torus billig: ein Schritt sind rund 8 n² Nachbarzugriffe. Die Demo fragt rückwärts: Gibt es zu einem Zielzustand y einen Vorgänger x mit F(x) = y, und was kostet es, ihn zu finden oder seine Nichtexistenz zu beweisen? Vehikel sind ein Bibliotheks-Constraint-Löser (CP-SAT) und ein gemischt-ganzzahliger Löser (HiGHS), die Wahrheit liefert die vollständige Aufzählung kleiner Tori. Gebaut als Existenzfrage ohne Zielfunktion; die Suche nach besonderen Mustern (etwa Still Lifes mit möglichst vielen Zellen) ist eine andere Aufgabe.

## Kernfrage

Auf dem endlichen Torus ist F nicht injektiv (zum Beispiel haben das leere Brett und eine einzelne lebende Zelle dasselbe Bild); bei endlicher Zustandsmenge heißt das: nicht jeder Zustand ist ein Bild, es gibt also Zustände ohne Vorgänger (Gärten Eden). Ein **Orphan** ist etwas anderes: ein endliches Muster ohne Vorgänger auf dem unendlichen Gitter; laut Kari (*Cellular Automata*, Skript 2026, Abschnitt 2.4) gibt es keins mit 6×6-Quadrat, während auf dem 6×6-Torus Zustände ohne Vorgänger gemessen sind. Wie häufig sind sie unter Zufallszuständen, wovon hängt das ab (Dichte p des Zielzustands, Größe n), und wie teuer ist die Antwort für einen Löser: gefunden, bewiesen kein Vorgänger oder nach der Zeitgrenze unbekannt?

Drei Ausgänge werden nie vermischt: **gefunden** (jeder gelieferte Vorgänger wird durch den Vorwärtsschritt bestätigt), **kein Vorgänger** (Auskunft des Lösers: `INFEASIBLE`; bei 90 Zuständen von einem zweiten Löser bestätigt) und **unbekannt** (Zeit- oder Konfliktgrenze; keine Aussage über die Existenz).

## Modell

Torus n×n (n ≥ 3; der 3×3-Torus ist der vollständige Graph K9), Zustände in {0,1}^(n×n), Regel B3/S23. Gesucht ist x mit F(x) = y.

* **Kodierung „Tabelle“ (CP-SAT):** je Zelle eine Binärvariable x, eine Ganzzahl s = Summe der acht Nachbarn und die Nebenbedingung (x, s) ∈ Z(y) mit erlaubten Paaren: y = 1 gilt für (0,3), (1,2), (1,3); y = 0 für die anderen 15 von 18 Paaren.
* **Kodierung „onehot“:** neun Binärvariablen je Zelle (genau eine ist 1) mit Implikationen für die verbotenen Paare. **HiGHS** löst dieselbe onehot-Fassung als Zulässigkeitsproblem (ein Faden).
* **Zwei Dichten, nie verwechseln:** p ist die Dichte des **Zielzustands** y (Bernoulli), q die Dichte eines **Startzustands** x₀, aus dem y = F(x₀) entsteht (sicher lösbar; die Dichte von y ist nicht q).
* **Zähleinheiten:** Konflikte (CP-SAT, bei festem Zufalls-Seed des Lösers deterministisch), Knoten (HiGHS), Sekunden (Verteilung, Rechner ausgelastet), Zustände (Aufzählung).

Formeln stehen im 📐-Expander der App: Zellbedingung, Transfermatrix für die Zahl der Vorgänger, Anteil ohne Vorgänger bei Bernoulli(p) als A_n(p) = Σ E_k p^k (1−p)^(N−k) mit den Zahlen E_k der Gärten Eden mit k lebenden Zellen.

## Methodik

* **Wahrheit durch Aufzählung:** n = 3 bis 5 vollständig (5×5: 33 554 432 Zustände, bitparallel in rund 3 s auf dem Mess-Rechner; in der App eingefroren, live rechnet sie n = 3 und 4). Zweites Zählverfahren: Zeilen-Transfermatrix (Spur eines Produkts von 4^n×4^n-Matrizen).
* **Messung für n = 6 bis 14:** Zufallszustände aus SplitMix64 (Kopie des Generators der Website-Werkzeuge mit Kopier-Test), CP-SAT mit einem Faden, Standardeinstellungen, Löser-Zufalls-Seed 0, Zeitgrenze 30 s je Zustand; HiGHS ein Faden. Nichts ist abgestimmt. Jedes gefundene x wird durch den Vorwärtsschritt geprüft (0 Prüfer-Fehler in allen Läufen).
* **Entscheidungskriterien vor dem Lauf:** stehen im Kopf von `tools/vrg_make_tables.py` (F1 bis F8), mit Datum; die Zufalls-Seed-Blöcke unterscheiden sich von allen Vormessungen.
* **Eingefroren und nachprüfbar:** Rohmessungen je Zustand in `data/raw/*.jsonl`, daraus `data/vrg_tables.json`; `python tools/vrg_make_tables.py --check` rechnet die Aufzählung neu, baut die Tabellen aus den Rohdateien neu auf, vergleicht und löst eine Stichprobe der Zustände neu (Ausgang gleich, Konflikte nur als Band).
* **Live in der App** (höchstens rund 10 s je Klick): Löser für n ≤ 8 mit Zeitgrenze 1 bis 8 s und optionaler Konflikt- bzw. Knotengrenze; für n = 9 und 10 zeigt die App die eingefrorene Messung.

## Befunde und Korrekturen gegenüber dem Plan

Die Vormessungen des Plans (`PLAN-08-vorgaenger.md`) wurden mit SplitMix64 neu gemessen, mit anderen Zufalls-Seed-Blöcken. Abweichungen, jeweils die neue Messung im Recht:

* **Aufwand bei n = 6 gegen p: flacher Gipfel statt Plateau.** Geplant war ein Plateau zwischen p = 0,35 und 0,45. Die drei 95-%-Bootstrap-Bereiche überlappen paarweise, aber p = 0,40 hat in 74,6 % der 4000 Ziehungen den größten Median (nach dem vor dem Lauf festgelegten Kriterium: ein Punkt in mehr als 50 % der Ziehungen heißt Gipfel). Bei n = 7 und 8 liegt der größte Median ebenfalls bei p = 0,40, mit Raster 0,05 und 60 bis 100 Zuständen je Zelle nicht aufgelöst. Die App sagt „flacher Gipfel, kein klares Plateau“.
* **„Über 0,9“:** Plan n = 6, 7 ab p = 0,55, n = 8 ab p = 0,45. Neu gemessen (kleinster Rasterpunkt mit Punktschätzung ≥ 0,9): n = 6 bei p = 0,55, n = 7 und 8 bei p = 0,50. Bei n = 8, p = 0,45 steht 0,85 (51 von 60).
* **Dichte 0,1, 6×6:** der Plan nannte 1 von 350; neu 0 von 350 (95-%-Obergrenze 0,9 %). Die Aussage bleibt eine Zählung mit Obergrenze, kein Beweis „keiner“; exakt gibt es Gärten Eden bei p = 0,1 auf dem 4×4- (14,0 %) und 5×5-Torus (0,29 %).
* **„Ab n = 12 reicht 30 s meist nicht“ gilt nur bei p = 0,5.** Neu: p = 0,5 21 von 22 unbekannt, p = 0,3 nur 8 von 22 (n = 12: 4 von 12; n = 14: 4 von 10; Plan gepoolt n = 12 15 von 30). Die App und die Kernbotschaft nennen die Zählung je p.
* **Bild gegen Zufallszustand:** der Median der Konflikte ist beim Bild in 4 von 5 Zellen kleiner. Ausnahme n = 8, q = 0,7 (y-Dichte 0,056; Bild 20, Zufallszustand 19 Konflikte): bei so dünnen Zuständen ist beides trivial.
* **n = 8, onehot und HiGHS:** von 10 Zuständen enden bei onehot 2 und bei HiGHS 1 in 30 s mit „unbekannt“; die Mediane (Konflikte bzw. Knoten, Sekunden) laufen über alle 10 Zustände, die Abbrüche mit ihrem Stand beim Abbruch. Nur der Konflikt-Median von onehot (8152) ist dadurch eine Untergrenze (ein abgebrochener Zustand liegt an der Mitte); bei den Sekunden und beim Knoten-Median von HiGHS liegen die Abbrüche oberhalb der Mitte, der Median ändert sich durch längeres Rechnen nicht.
* Die Vorwärtszeit (6 bis 15 µs im Plan) ist keine eingefrorene Zahl mehr: die App misst den Schritt live auf dem jeweiligen Rechner.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen: Zufallszustände (Bernoulli(p)) auf dem Torus, Moore-Nachbarschaft, B3/S23, diese Kodierung, dieser Löser, 30 s, ein Faden. Anteile aus Messungen sind Zählungen aus Stichproben (Standardfehler bei n = 6 bis 8: 0,01 bis 0,06).

| Frage | Befund | Test |
|---|---|---|
| Wie viele Zustände haben keinen Vorgänger (alle Zustände, exakt)? | 3×3: 384 von 512 (0,750); 4×4: 47 657 von 65 536 (0,727); 5×5: 25 033 436 von 33 554 432 (0,746); nicht monoton in n. Bilder (haben einen Vorgänger): 128, 17 879, 8 520 996 | `test_aufzaehlung_zahlen` |
| Exakter Anteil bei Bernoulli(p), 3×3 / 4×4 / 5×5 | p = 0,1: 0,605 / 0,140 / 0,0029; p = 0,3: 0,788 / 0,485 / 0,251; p = 0,5: 0,750 / 0,727 / 0,746; p = 0,7: 0,886 / 0,843 / 0,945 | `test_exakter_anteil_bei_bernoulli_p` |
| Wo erreicht der exakte Anteil 0,5? | p_halb auf dem Raster 0,01: 3×3 0,08; 4×4 0,31; 5×5 0,40. 3×3 ist nicht monoton in p (0,808 bei 0,25; 0,735 bei 0,45); 5×5 überschreitet 0,9 auf dem Raster 0,05 erst bei p = 0,65 | `test_p_halb_exakt_und_nicht_monoton_in_p_und_n` |
| Anteil ohne Vorgänger gegen p, n = 6 bis 8 (2550 Zustände, 0 unbekannt, 0 Prüfer-Fehler) | n = 6 (150 je Zelle): p = 0,2 10; 0,3 40; 0,4 118; 0,5 134; 0,6 149 ohne Vorgänger. n = 7 (100): 1; 35; 74; 95; 99. n = 8 (60): p = 0,3 18; 0,4 39; 0,5 58 | `test_anteil_ohne_vorgaenger_gegen_p_n6_bis_8` |
| p_halb und „über 0,9“ | p_halb (n = 4 bis 8): 0,31; 0,40; 0,34; 0,34; 0,35, nicht monoton in n. Erster Rasterpunkt mit Anteil ≥ 0,9: n = 6 bei 0,55, n = 7 und 8 bei 0,50. Kein Schärfemaß gemessen; „Phasenübergang“ wird nicht behauptet | `test_p_halb_gemessen_und_ueber_neun_zehntel` |
| Dichte 0,1 | ohne Vorgänger: 6×6 0 von 350 (Obergrenze 0,9 %); 7×7 und 8×8 je 0 von 200 (1,5 %); 9×9, 10×10, 12×12, 14×14 je 0 von 100 (3,0 %); 4×4 exakt 14,0 %, 5×5 exakt 0,29 %. Obergrenzen sind keine Beweise | `test_dichte_0_1_zaehlungen_und_obergrenzen` |
| Ist bei diesem Löser „kein Vorgänger“ aufwendiger als „gefunden“? | Bei diesem Löser ist in allen Zellen mit mindestens 10 Fällen je Ausgang der Median der Konflikte der Zustände ohne Vorgänger größer als der der Zustände mit Vorgänger: n = 6 8 von 8, n = 7 5 von 5, n = 8 3 von 3; z. B. n = 8, p = 0,3: 14 508 gegen 1741. Die beiden Gruppen sind verschiedene Zustände (nicht dasselbe y), die Zellen nicht unabhängig voneinander | `test_beweis_teurer_als_suche_zaehlung` |
| Aufwand bei n = 6 gegen p | Median der Konflikte 1218 (p = 0,35), 1286 (0,40), 1179 (0,45); Bereiche 1136 bis 1348, 1194 bis 1354, 1054 bis 1249; p = 0,40 in 74,6 % der Ziehungen am größten: flacher Gipfel. Größter Median bei n = 6, 7, 8 jeweils bei p = 0,40 (1286; 4246; 9052) | `test_n6_bereiche_und_flacher_gipfel` |
| HiGHS gegen CP-SAT | auf 90 gemeinsam gelösten Zuständen (n ≤ 7) 0 abweichende Ausgänge | `test_highs_stimmt_mit_cpsat_ueberein` |
| Aufwand gegen n bei p = 0,5 | Median der Konflikte n = 4 bis 10: 122; 401; 1025; 3563; 6560; 14 743; 19 939 (Zustände 30; 30; 150; 100; 60; 15; 15). Median-Verhältnis je Schritt in n: 2,34 (n = 4 bis 10), 2,18 (n = 5 bis 10), über alle Zustände gerechnet, auch bei sich änderndem Anteil ohne Vorgänger (n = 4: 21 von 30, n = 10: 15 von 15); kein Wachstumsgesetz. n = 10: Median 12,8 s | `test_aufwand_gegen_n` |
| Kodierung und Löser (p = 0,5; n = 6, 7: 20 Zustände, n = 8: 10) | Median Konflikte (HiGHS: Knoten) / Sekunden: n = 6 Tabelle 917 / 0,17, onehot 1327 / 0,40, HiGHS 662 / 1,12; n = 7 3662 / 0,75, 3802 / 3,56, 2996 / 3,90; n = 8 8510 / 3,09, 8152 / 19,02, 9778 / 14,53. Konflikte der beiden CP-SAT-Aufbauten bei n = 8 innerhalb von 5 %, bei n = 6 um 45 % verschieden; Sekunden bei n = 8 über fünffach auseinander: Konflikte sind keine Zeit | `test_kodierung_und_loeser` |
| Bild eines Zufallszustands gegen Zufallszustand ähnlicher Dichte (n = 8, je 40; der Zufallszustand wird mit der mittleren Dichte der Bilder gezogen, seine tatsächliche Dichte weicht etwas ab) | y-Dichte nicht q: q = 0,1 → 0,029; 0,3 → 0,332; 0,5 → 0,277; 0,7 → 0,056. Bild immer gefunden (40 von 40); Median Konflikte Bild gegen Zufallszustand: q = 0,3 923 gegen 4402 (10 von 40 ohne Vorgänger), q = 0,5 350 gegen 1615 (6 von 40); die Zufallszustände enthalten Zustände ohne Vorgänger, bei denen die Suche per Beweis endet, Bilder sind dagegen per Konstruktion lösbar | `test_bild_gegen_zufallszustand_n8` |
| In wie vielen Zellen ist das Bild leichter, und n = 10? | 4 von 5 Zellen (Ausnahme q = 0,7). n = 10, q = 0,3: Bilder 16 von 16 gefunden; Zufallszustand ähnlicher Dichte 5 gefunden, 9 ohne Vorgänger, 2 unbekannt, Median 30 890 Konflikte | `test_bild_kleiner_in_vier_von_fuenf_zellen_und_n10` |
| Bilder bei n = 14 | Bilder (alle lösbar): bei q = 0,3 blieben 2 von 12 nach 30 s unbekannt (10 von 12 gefunden), bei q = 0,5 12 von 12 gefunden; ein Faden, eine Zeitgrenze, wenige Zustände: kein Beleg für eine Regel | `test_n14_bilder_loesbar_aber_nicht_immer_in_30_s_gefunden` |
| Große n: „unbekannt“ nach 30 s | n = 12, p = 0,3: 4 von 12; p = 0,5: 11 von 12 (1 ohne Vorgänger); n = 14, p = 0,3: 4 von 10; p = 0,5: 10 von 10. Konflikte je Sekunde (Median durch Median): 1301; 774; 924; 533. Zusammen p = 0,3: 8 von 22, p = 0,5: 21 von 22 | `test_grosse_n_unbekannt` |

Die Aufzählung und das Transfermatrix-Verfahren (3×3: 128 Bilder, 84 Vorgänger für „alles lebend“, 302 für „leer“ usw.) prüfen `tests/test_oracle_vorgaenger.py` gegen die Definition der Regel.

## Ehrliche Grenzen

* **Zufallszustände auf kleinen Tori, nicht gebaute Muster.** Die Literatur zeigt NP- bzw. coNP-Vollständigkeit für gebaute Muster endlicher Träger auf der unendlichen Ebene (Salo, Törmä, arXiv 2308.10198, aus der Literatur, Zusammenfassung und Einleitung gelesen). Hier wird nur gemessen, was ein Löser bei Zufallszuständen bis n = 14 kostet. „Rückwärts ist NP-schwer“ steht hier nicht.
* **Aufwand ist Löser, Kodierung, Einstellung und Zeitgrenze:** ein Faden, Standardeinstellungen, 30 s, nicht abgestimmt; ein reiner SAT-Löser, mehrere Fäden und abgestimmte Kodierungen sind nicht gemessen. „Unbekannt nach 30 s“ sagt auch etwas über die Wanduhr (Konflikte je Sekunde sinken mit n).
* **Sekunden hängen am Rechner.** Gemessen auf einem ausgelasteten Windows-Rechner (Python 3.14.6, OR-Tools 9.15.6755, highspy 1.16.1); Cloud-Zeiten sind nicht gemessen. Konflikte sind bei festem Zufalls-Seed des Lösers deterministisch, aber über Versionen und Plattformen nicht garantiert gleich.
* **Stichproben:** 10 bis 350 Zustände je Zelle, Raster 0,05; kleine Unterschiede (etwa der Gipfel bei n = 7, 8) sind nicht aufgelöst. Bei n = 9 und 10 liegen nur 15 Zustände vor.
* **Der Anteil ist über n nicht monoton** (exakt 0,750; 0,727; 0,746 bei p = 0,5): ein kleiner Torus ist kein Modell eines großen. Der 3×3-Torus ist K9.
* **Andere Ränder, Nachbarschaften und Regeln** sind nicht gemessen; der Anteil ohne Vorgänger bei festem Rand ist eine andere Zahl.
* **Modell, keine Wirklichkeit:** erfundene Zufallszustände eines Zellularautomaten; keine Aussage über Lebewesen oder Verkehr.
* **Nicht geprüft:** Streamlit-Cloud-Wheels für `ortools` und `highspy` auf der dort gewählten Python-Version; Rechenzeiten der Cloud (der App-Text nennt „höchstens rund 10 s je Klick“ als Plan für den Rechner, auf dem gemessen wurde).

## Tests

146 Tests, rund 100 Sekunden (ein Prozess, ein Faden, ein Lauf auf einem geteilten Rechner):

* **Orakel gegen die Definition** (`test_oracle_vorgaenger.py`): Schritt gegen Schleife nach der Regeldefinition und gegen Faltung; bitparallele Aufzählung gegen die Definition; Handwerte 3×3 (384, 128, 84, 302, 127 Fixpunkte, Einschwingzeit 2) und 4×4 (17 879, 47 657); Transfermatrix gegen Aufzählung (3×3, 4×4, 5×5); CP-SAT und HiGHS gegen Aufzählung (Ausgang und Vorgängerzahl); Bilder immer lösbar; Grenzen ergeben `unbekannt`.
* **Claims** (`test_claims.py`): jede Zahl dieser README über dieselben Auswertungsfunktionen wie die App; **Tabellen** (`test_tabellen.py`): Rohdaten ergeben die Tabelle, unabhängiges Nachzählen, keine Prüfer-Fehler, Aufzählung 3 bis 5 neu gerechnet, Stichprobe der Zustände neu gelöst.
* **Verdikte, Randfälle, Presets** (jedes Preset zeigt, was sein Name sagt; der Fall wird nachgelöst), **Oberfläche** (AppTest: jeder Regler am Minimum und Maximum, jede Option, jeder Knopf, Permalink, n = 9 und 10 eingefroren), Layout, Footer, Laufzeit-Importe, `modul_frisch`, SplitMix64-Kopier-Test.
* Kein Test hängt an einer Laufzeit; Löserzahlen werden nur aus der eingefrorenen Datei gelesen oder als Ausgang nachgelöst.

## Dateistruktur

| Datei | Inhalt |
|---|---|
| `app.py` | Streamlit-App: Kopf, Seitenleiste mit Schnellstart, Ergebnisblock, sechs Experimente, Grenzen, 📐-Expander |
| `vrg_rng.py` | SplitMix64 (Kopie mit Kopier-Test) |
| `vrg_life.py` | Vorwärtsschritt auf dem Torus, Zufallszustand, Textbild |
| `vrg_enum.py` | bitparallele Aufzählung (n = 3 bis 5), Gärten Eden nach Zahl lebender Zellen, Anteil bei Bernoulli(p) |
| `vrg_transfer.py` | Zeilen-Transfermatrix: Zahl der Vorgänger (n ≤ 4 live) |
| `vrg_modell.py` | CP-SAT-Modelle „Tabelle“ und „onehot“, HiGHS-Modell |
| `vrg_loeser.py` | Löser-Aufrufe mit den drei Ausgängen und der Vorwärtsprobe |
| `vrg_evaluation.py` | Kennzahlen und Verdikte (reine Funktionen), liest `data/vrg_tables.json` |
| `vrg_constants.py`, `vrg_presets.py`, `vrg_layout.py`, `vrg_visualization.py`, `modul_frisch.py` | Regler, Presets (Schnellstart), Kopf, Abbildungen, Nachladen der Hilfsmodule |
| `data/vrg_tables.json`, `data/raw/*.jsonl` | eingefrorene Tabellen und Rohmessungen je Zustand |
| `tools/vrg_make_tables.py` | Erzeuger der Tabellen (`exakt`, `messen`, `zusammenbauen`, `--check`), Kriterien vor dem Lauf |
| `tests/` | Orakel, Claims, Tabellen, Verdikte, Randfälle, Presets, Oberfläche, Layout, Footer |
| `.github/workflows/tests.yml`, `.streamlit/config.toml`, `.gitignore`, `requirements*.txt` | CI, Streamlit-Einstellungen, Abhängigkeiten (`ortools==9.15.6755`, `highspy==1.16.1` gepinnt) |

## Bewusst nicht umgesetzt

* Zustandsgraph und Zählzahlen kleiner Tori (anderes Stück der Linie); Muster mit Zielfunktion (Still Life mit möglichst vielen Zellen); gebaute Muster auf der Ebene.
* Ein reiner SAT-Löser, mehrere Fäden, Abstimmung der Kodierungen.
* Live-Aufzählung für 5×5 (rund 3 s auf dem Mess-Rechner, hoher Speicherbedarf; eingefroren, bis die Cloud-Zeit gemessen ist).
* Feste Ränder, andere Nachbarschaften, andere Regeln; nicht quadratische Tori; n > 14.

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
python tools/vrg_make_tables.py --check
```

## Urheberschaft

Idee, Modell, Code und Texte sind KI-gestützt entstanden; die Prüfung läuft automatisiert (Tests, Orakel, Rohdaten-Nachrechnung) und durch den Betreiber nur stichprobenartig. Literaturangaben stammen aus Zusammenfassungen und Einleitungen und sind vor einer Veröffentlichung am Original zu prüfen.

Gebaut mit Streamlit, Plotly, NumPy, OR-Tools (CP-SAT) und HiGHS.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
