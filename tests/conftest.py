"""Gemeinsame Hilfen: die Definition der Regel als Schleife (unabhängig von `vrg_life.schritt`), Mini-Instanzen von Hand und die Aufzählung des 5×5-Torus (einmal je Sitzung)."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import vrg_enum as E  # noqa: E402


def schritt_def(x):
    """B3/S23 auf dem Torus nach der Definition aus der Literatur, mit Schleifen über Zellen und Nachbarn (kein numpy-Schiebe, kein Bitrechnen)."""
    n = len(x)
    y = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            s = sum(int(x[(i + a) % n][(j + b) % n]) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0))
            y[i][j] = 1 if (s == 3 or (int(x[i][j]) == 1 and s == 2)) else 0
    return np.array(y, dtype=np.int8)


def feld(n, *lebend):
    """n×n-Zustand mit lebenden Zellen an den Koordinaten (i, j)."""
    x = np.zeros((n, n), dtype=np.int8)
    for i, j in lebend:
        x[i, j] = 1
    return x


@pytest.fixture(scope="session")
def bild5():
    """Bild von F auf dem 5×5-Torus (Bool-Feld über 2^25 Zustände), einmal je Sitzung aufgezählt (rund 3 bis 9 s)."""
    return E.bild_feld(5)
