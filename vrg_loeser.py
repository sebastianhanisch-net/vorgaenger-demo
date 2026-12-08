"""Löser-Aufrufe der Vorgängersuche. Der Ausgang kommt allein aus der Auskunft des Lösers, jedes gefundene x geht durch den Vorwärtsschritt.

Drei Ausgänge, nie vermischt: **gefunden** (ein x mit F(x) = y, geprüft), **kein Vorgänger** (der Löser hat die Unlösbarkeit bewiesen: ein Garten Eden),
**unbekannt** (Zeit- oder Konfliktgrenze erreicht, keine Aussage; nie „kein Vorgänger“). Dazu **fehlt** (Bibliothek nicht installiert).
Zähleinheiten: Konflikte (CP-SAT, bei festem Löser-Zufalls-Seed deterministisch), Knoten (HiGHS), Sekunden (Wanduhr eines Fadens, Verteilung)."""

import time
from dataclasses import dataclass

import numpy as np

import vrg_life as L
import vrg_modell as M

GEFUNDEN, KEIN_VORGAENGER, UNBEKANNT, FEHLT = "gefunden", "kein_vorgaenger", "unbekannt", "fehlt"
EINHEIT = {"tabelle": "Konflikte", "onehot": "Konflikte", "highs": "Knoten"}


@dataclass(frozen=True)
class Ergebnis:
    ausgang: str
    x: np.ndarray | None        # Vorgänger bei „gefunden“, sonst None
    sekunden: float
    aufwand: int | None         # Konflikte (CP-SAT) bzw. Knoten (HiGHS)
    einheit: str
    status_roh: str             # Statusname des Lösers, unverändert
    probe_ok: bool | None       # F(x) == y? None, wenn kein x vorliegt


def vorwaertsprobe(x, y) -> bool:
    """Unabhängiger Prüfer: erzeugt der Schritt aus x genau y? (Läuft auch in der App, nicht nur im Test.)"""
    return bool(np.array_equal(L.schritt(x), np.asarray(y)))


def cpsat_vorhanden() -> bool:
    try:
        import ortools  # noqa: F401
    except ImportError:
        return False
    return True


def highs_vorhanden() -> bool:
    try:
        import highspy  # noqa: F401
    except ImportError:
        return False
    return True


def loese_cpsat(y, aufbau: str = "tabelle", zeitgrenze: float = 5.0, konfliktgrenze: int | None = None, zufalls_seed: int = 0) -> Ergebnis:
    """CP-SAT mit einem Faden. `konfliktgrenze` (None = keine) setzt `max_number_of_conflicts`; ist sie erreicht, lautet der Status UNKNOWN."""
    if not cpsat_vorhanden():
        return Ergebnis(FEHLT, None, 0.0, None, EINHEIT[aufbau], "ortools nicht installiert", None)
    from ortools.sat.python import cp_model

    y = L.pruefe_zustand(y)
    modell, x = M.baue_cpsat(y, aufbau)
    loeser = cp_model.CpSolver()
    loeser.parameters.num_workers = 1
    loeser.parameters.max_time_in_seconds = float(zeitgrenze)
    loeser.parameters.random_seed = int(zufalls_seed)
    if konfliktgrenze:
        loeser.parameters.max_number_of_conflicts = int(konfliktgrenze)
    t0 = time.perf_counter()
    status = loeser.Solve(modell)
    dt = time.perf_counter() - t0
    name = loeser.StatusName(status)
    n = y.shape[0]
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        g = np.array([[loeser.Value(x[i][j]) for j in range(n)] for i in range(n)], dtype=np.int8)
        return Ergebnis(GEFUNDEN, g, dt, int(loeser.NumConflicts()), "Konflikte", name, vorwaertsprobe(g, y))
    if status == cp_model.INFEASIBLE:
        return Ergebnis(KEIN_VORGAENGER, None, dt, int(loeser.NumConflicts()), "Konflikte", name, None)
    if status == cp_model.UNKNOWN:
        return Ergebnis(UNBEKANNT, None, dt, int(loeser.NumConflicts()), "Konflikte", name, None)
    raise RuntimeError(f"unerwarteter CP-SAT-Status {name}")


def loese_highs(y, zeitgrenze: float = 5.0, knotengrenze: int | None = None) -> Ergebnis:
    """HiGHS (gemischt-ganzzahlig, ein Faden). Gefunden nur bei zulässiger Lösung, kein Vorgänger nur bei Modellstatus „Infeasible“, sonst unbekannt."""
    if not highs_vorhanden():
        return Ergebnis(FEHLT, None, 0.0, None, "Knoten", "highspy nicht installiert", None)
    y = L.pruefe_zustand(y)
    n = y.shape[0]
    h, xi = M.baue_highs(y, zeitgrenze, knotengrenze)
    t0 = time.perf_counter()
    h.run()
    dt = time.perf_counter() - t0
    modellstatus = h.modelStatusToString(h.getModelStatus())
    info = h.getInfo()
    knoten = int(info.mip_node_count)
    if info.primal_solution_status == 2:
        werte = h.getSolution().col_value
        g = np.array([[1 if werte[xi[(i, j)]] > 0.5 else 0 for j in range(n)] for i in range(n)], dtype=np.int8)
        return Ergebnis(GEFUNDEN, g, dt, knoten, "Knoten", modellstatus, vorwaertsprobe(g, y))
    if modellstatus == "Infeasible":
        return Ergebnis(KEIN_VORGAENGER, None, dt, knoten, "Knoten", modellstatus, None)
    return Ergebnis(UNBEKANNT, None, dt, knoten, "Knoten", modellstatus, None)


def suche_vorgaenger(y, aufbau: str = "tabelle", zeitgrenze: float = 5.0, grenze_aufwand: int | None = None, zufalls_seed: int = 0) -> Ergebnis:
    """Einheitlicher Aufruf: `aufbau` „tabelle“ / „onehot“ (CP-SAT) oder „highs“; `grenze_aufwand` = Konfliktgrenze (CP-SAT) bzw. Knotengrenze (HiGHS)."""
    if aufbau == "highs":
        return loese_highs(y, zeitgrenze, grenze_aufwand)
    return loese_cpsat(y, aufbau, zeitgrenze, grenze_aufwand, zufalls_seed)
