"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets.

Rechenbudget (DEMO-PLAYBOOK §1c): live höchstens 10 s je Klick (Wanduhr, ein Kern). Der Löser läuft in der App nur für n <= N_LIVE_MAX = 8 und mit Zeitgrenze
ZEIT_MAX = 8 s (dazu Modellbau, bei n = 8 rund 0,05 s); n = 9 und 10 sind eingefroren (data/vrg_tables.json). Die Aufzählung von n = 5 (rund 3 s lokal, 240 MiB)
ist eingefroren; live rechnet die App n = 3 und 4 (Aufzählung 65 536 Zustände: Millisekunden)."""

N_MIN, N_MAX, DEFAULT_N = 3, 10, 6        # Seitenlänge des Torus; Modellgröße 9·n² Binärvariablen (onehot), n = 10: 900
N_LIVE_MAX = 8                            # größtes n, für das der Löser live läuft; darüber nur eingefrorene Messung
P_MIN, P_MAX, P_STEP, DEFAULT_P = 0.05, 0.95, 0.05, 0.30
SEED_MAX, DEFAULT_SEED = 999999, 2
ZEIT_MIN, ZEIT_MAX, DEFAULT_ZEIT = 1, 8, 5              # Zeitgrenze des Lösers in Sekunden (höchstens 10 s je Klick, Modellbau eingerechnet)
GRENZE_OPTIONEN = (0, 500, 1000, 2000, 5000)           # Konflikt- bzw. Knotengrenze; 0 = keine
DEFAULT_GRENZE = 0
Q_MIN, Q_MAX, Q_STEP, DEFAULT_Q = 0.10, 0.90, 0.10, 0.30
N_Q_LIVE = 8                              # Experiment „Start- gegen Zieldichte“ rechnet live auf dem 8×8-Torus
N_GROSS_LIVE = 12                         # Experiment „unbekannt“: ein Zustand auf dem 12×12-Torus, nur auf Knopfdruck
N_KODIERUNG_LIVE = 6                      # Experiment „Kodierung und Löser“: ein Zustand auf dem 6×6-Torus, nur auf Knopfdruck
ZEIT_KNOPF = 5.0                          # Zeitgrenze des Knopfs mit einem Lauf (Experiment „unbekannt“) in Sekunden
ZEIT_KNOPF_PLANTED = 4.0                  # zwei Läufe je Klick (Bild und Zufallszustand): höchstens 8 s Löserzeit
ZEIT_KNOPF_KODIERUNG = 3.0                # drei Läufe je Klick (drei Aufbauten): höchstens 9 s Löserzeit
N_TABELLE = (3, 4, 5)                     # Tori, die vollständig aufgezählt sind
TLIM_TABELLEN = 30.0                      # Zeitgrenze der eingefrorenen Messungen in Sekunden

AUFBAU_LABELS = {
    "tabelle": "CP-SAT, Tabelle",
    "onehot": "CP-SAT, onehot",
    "highs": "HiGHS, onehot",
}

COLOR_ALIVE = "#2F6B65"
COLOR_DEAD = "#F2F2F2"
COLOR_LINE = ("#4c78a8", "#f58518", "#54a24b", "#b279a2", "#e45756")
COLOR_GEFUNDEN = "#54a24b"
COLOR_OHNE = "#e45756"
COLOR_UNBEKANNT = "#9d9d9d"

PRESET_ORDER = (
    "Standardfall: 6×6, p = 0,30",
    "Garten Eden: 6×6, p = 0,50",
    "Ohne Effekt: dünn besetzt, p = 0,10",
    "Kleinster Torus: 3×3",
    "Größer: 8×8 mit Zeitgrenze",
    "Anderer Löser: HiGHS",
    "Eingefroren: 10×10",
)
# Seeds der Presets sind so gewählt, dass der Name stimmt (tests/test_presets.py löst jeden Fall nach).
PRESETS = {
    "Standardfall: 6×6, p = 0,30": {"n": 6, "p": 0.30, "seed": 2, "aufbau": "tabelle", "zeit": 5, "grenze": 0, "q": 0.30},
    "Garten Eden: 6×6, p = 0,50": {"n": 6, "p": 0.50, "seed": 1, "aufbau": "tabelle", "zeit": 5, "grenze": 0, "q": 0.30},
    "Ohne Effekt: dünn besetzt, p = 0,10": {"n": 6, "p": 0.10, "seed": 1, "aufbau": "tabelle", "zeit": 5, "grenze": 0, "q": 0.30},
    "Kleinster Torus: 3×3": {"n": 3, "p": 0.50, "seed": 8, "aufbau": "tabelle", "zeit": 5, "grenze": 0, "q": 0.30},
    "Größer: 8×8 mit Zeitgrenze": {"n": 8, "p": 0.40, "seed": 1, "aufbau": "tabelle", "zeit": 3, "grenze": 0, "q": 0.30},
    "Anderer Löser: HiGHS": {"n": 6, "p": 0.30, "seed": 2, "aufbau": "highs", "zeit": 5, "grenze": 0, "q": 0.30},
    "Eingefroren: 10×10": {"n": 10, "p": 0.50, "seed": 1, "aufbau": "tabelle", "zeit": 5, "grenze": 0, "q": 0.30},
}
PRESET_HELP = {
    "Standardfall: 6×6, p = 0,30": "Zufallszustand auf dem 6×6-Torus, jede Zelle mit Wahrscheinlichkeit 0,30 lebendig; CP-SAT (Tabelle) sucht einen Vorgänger.",
    "Garten Eden: 6×6, p = 0,50": "Dichte 0,50: auf dem 6×6-Torus hat die Mehrheit der Zufallszustände keinen Vorgänger; hier ein solcher Zustand (Beweis durch den Löser).",
    "Ohne Effekt: dünn besetzt, p = 0,10": "Bei Dichte 0,10 hat ein 6×6-Zufallszustand fast immer einen Vorgänger: der Löser findet ihn sofort, der Fall zeigt keinen Garten Eden.",
    "Kleinster Torus: 3×3": "Auf dem 3×3-Torus sind die acht Nachbarn einer Zelle alle anderen Zellen (vollständiger Graph K9): kein Modell größerer Tori.",
    "Größer: 8×8 mit Zeitgrenze": "8×8, p = 0,40, Zeitgrenze 3 s: je nach Rechner endet die Suche mit gefunden, kein Vorgänger oder unbekannt.",
    "Anderer Löser: HiGHS": "Derselbe Zustand wie im Standardfall, gelöst von HiGHS (gemischt-ganzzahlig, onehot-Zeilen) statt CP-SAT.",
    "Eingefroren: 10×10": "Für n = 9 und 10 rechnet die App nicht live: gezeigt wird die eingefrorene Messung (30 s Zeitgrenze) für diese Größe.",
}
