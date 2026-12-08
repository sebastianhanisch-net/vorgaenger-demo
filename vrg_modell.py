"""Die Vorgängersuche als Erfüllbarkeitsaufgabe: je Zelle eine Binärvariable x, ein Ganzzahl-Summe s der acht Nachbarn und die Bedingung „(x, s) erlaubt für y“.

Eine Einheit je Nebenbedingungsfamilie (DEMO-PLAYBOOK §1b): `erlaubte_paare` ist die Regel als Tabelle, `add_zellbedingung_tabelle` und `add_zellbedingung_onehot`
bauen sie in CP-SAT, `baue_highs` in HiGHS. Die Bibliotheken werden erst in den Funktionen importiert (kürzerer Kaltstart).
Aufbauten: „tabelle“ (CP-SAT, `AddAllowedAssignments` auf (x, s)), „onehot“ (CP-SAT, neun Binärvariablen je Zelle, Implikationen für die verbotenen Paare),
„highs“ (HiGHS, gemischt-ganzzahlig, dieselben onehot-Zeilen, nur Zulässigkeit)."""

import numpy as np

AUFBAUTEN = ("tabelle", "onehot", "highs")


def nachbarn(n: int) -> dict:
    """Für jede Zelle (i, j) die acht Nachbarn mit Umlauf (n >= 3: acht verschiedene)."""
    if n < 3:
        raise ValueError("n >= 3")
    return {(i, j): [((i + a) % n, (j + b) % n) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
            for i in range(n) for j in range(n)}


def erlaubte_paare(yv: int) -> set:
    """Erlaubte (x, s) für den Zielwert yv (s = Zahl lebender Nachbarn): y = 1 ⇔ (0, 3), (1, 2), (1, 3) (3 von 18 Paaren); y = 0 ⇔ die anderen 15."""
    if yv == 1:
        return {(0, 3), (1, 2), (1, 3)}
    return {(x, s) for x in (0, 1) for s in range(9)} - {(0, 3), (1, 2), (1, 3)}


def add_zellbedingung_tabelle(modell, x, y, nb):
    """CP-SAT, Aufbau „tabelle“: s = Summe der Nachbarn, (x, s) liegt in der Paartabelle des Zielwerts."""
    n = y.shape[0]
    for i in range(n):
        for j in range(n):
            s = modell.NewIntVar(0, 8, f"s{i}_{j}")
            modell.Add(s == sum(x[a][b] for (a, b) in nb[(i, j)]))
            modell.AddAllowedAssignments([x[i][j], s], sorted(erlaubte_paare(int(y[i, j]))))


def add_zellbedingung_onehot(modell, x, y, nb):
    """CP-SAT, Aufbau „onehot“: genau ein z_k (k = Zahl lebender Nachbarn); verbotene Paare als Implikationen z_k ⇒ x bzw. z_k ⇒ ¬x."""
    n = y.shape[0]
    for i in range(n):
        for j in range(n):
            z = [modell.NewBoolVar(f"z{i}_{j}_{k}") for k in range(9)]
            modell.AddExactlyOne(z)
            modell.Add(sum(k * z[k] for k in range(9)) == sum(x[a][b] for (a, b) in nb[(i, j)]))
            erlaubt = erlaubte_paare(int(y[i, j]))
            for k in range(9):
                if (0, k) not in erlaubt:
                    modell.AddImplication(z[k], x[i][j])
                if (1, k) not in erlaubt:
                    modell.AddImplication(z[k], x[i][j].Not())


def baue_cpsat(y, aufbau: str):
    """Modell und Variablenfeld x für CP-SAT; `aufbau` „tabelle“ oder „onehot“. Keine Zielfunktion (reine Erfüllbarkeitsaufgabe)."""
    from ortools.sat.python import cp_model

    if aufbau not in ("tabelle", "onehot"):
        raise ValueError(f"unbekannter CP-SAT-Aufbau {aufbau}")
    y = np.asarray(y)
    n = y.shape[0]
    modell = cp_model.CpModel()
    x = [[modell.NewBoolVar(f"x{i}_{j}") for j in range(n)] for i in range(n)]
    nb = nachbarn(n)
    (add_zellbedingung_tabelle if aufbau == "tabelle" else add_zellbedingung_onehot)(modell, x, y, nb)
    return modell, x


def baue_highs(y, zeitgrenze: float, knotengrenze: int | None = None):
    """HiGHS-Modell (gemischt-ganzzahlig, nur Zulässigkeit, ein Faden) und die Spaltennummern der x-Variablen. `threads` steht vor dem ersten `run()`."""
    import highspy

    y = np.asarray(y)
    n = y.shape[0]
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("threads", 1)
    h.setOptionValue("time_limit", float(zeitgrenze))
    if knotengrenze:
        h.setOptionValue("mip_max_nodes", int(knotengrenze))
    inf = highspy.kHighsInf
    ganz = highspy.HighsVarType.kInteger
    xi = {}
    for i in range(n):
        for j in range(n):
            xi[(i, j)] = h.getNumCol()
            h.addVar(0.0, 1.0)
            h.changeColIntegrality(xi[(i, j)], ganz)
    nb = nachbarn(n)
    for i in range(n):
        for j in range(n):
            z = []
            for k in range(9):
                z.append(h.getNumCol())
                h.addVar(0.0, 1.0)
                h.changeColIntegrality(z[k], ganz)
            h.addRow(1.0, 1.0, 9, np.array(z, dtype=np.int32), np.ones(9))
            idx = list(z) + [xi[c] for c in nb[(i, j)]]
            val = [float(k) for k in range(9)] + [-1.0] * 8
            h.addRow(0.0, 0.0, len(idx), np.array(idx, dtype=np.int32), np.array(val))
            c = xi[(i, j)]
            erlaubt = erlaubte_paare(int(y[i, j]))
            for k in range(9):
                if (0, k) not in erlaubt:       # x = 0 und s = k verboten: z_k − x ≤ 0
                    h.addRow(-inf, 0.0, 2, np.array([z[k], c], dtype=np.int32), np.array([1.0, -1.0]))
                if (1, k) not in erlaubt:       # x = 1 und s = k verboten: z_k + x ≤ 1
                    h.addRow(-inf, 1.0, 2, np.array([z[k], c], dtype=np.int32), np.array([1.0, 1.0]))
    return h, xi
