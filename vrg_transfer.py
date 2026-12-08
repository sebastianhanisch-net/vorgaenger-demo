"""Zahl der Vorgänger eines Zustands durch Zeilen-Transfermatrix (zweite, von der Aufzählung unabhängige Zählung).

Zustand der Kette = (Zeile i−1, Zeile i); der Übergang zu (Zeile i, Zeile i+1) ist erlaubt, wenn die Nachfolgezeile von Zeile i bei den Nachbarzeilen i−1 und i+1
genau die vorgegebene Zielzeile y_i ist. Die Zahl der Vorgänger von y ist die Spur des Produkts der n Übergangsmatrizen (Torus: die Kette schließt sich).
Die Matrizen haben 4^n Zeilen und Spalten: 64 (n = 3), 256 (n = 4), 1024 (n = 5), 4096 (n = 6) – ab n = 6 ist das keine Wahl mehr, der Löser wird gebraucht.
Die App benutzt es bis n = 4; die Tests auch für n = 5."""

import itertools

import numpy as np

N_MAX_APP = 4


def zeilentabelle(n: int) -> np.ndarray:
    """tab[a, b, c] = Nachfolgezeile der mittleren Zeile b bei oberer Zeile a und unterer Zeile c (Spalten umlaufend), als Ganzzahl."""
    R = 1 << n
    tab = np.zeros((R, R, R), dtype=np.int32)
    for a, b, c in itertools.product(range(R), repeat=3):
        zeile = 0
        for j in range(n):
            s = 0
            for rr in (a, b, c):
                for dj in (-1, 0, 1):
                    s += (rr >> ((j + dj) % n)) & 1
            lebend = (b >> j) & 1
            s -= lebend
            if s == 3 or (lebend and s == 2):
                zeile |= 1 << j
        tab[a, b, c] = zeile
    return tab


def zeilen_von(y) -> list[int]:
    """Zeilen eines Zustands als Ganzzahlen (Bit j = Spalte j)."""
    a = np.asarray(y)
    return [int(sum(int(a[i, j]) << j for j in range(a.shape[1]))) for i in range(a.shape[0])]


def vorgaenger_zahl(y, tab=None) -> int:
    """Zahl aller Zustände x mit F(x) = y (0 heißt: y ist ein Garten Eden)."""
    a = np.asarray(y)
    n = a.shape[0]
    tab = zeilentabelle(n) if tab is None else tab
    R = 1 << n
    zeilen = zeilen_von(a)
    ia, ib, ic = np.meshgrid(np.arange(R), np.arange(R), np.arange(R), indexing="ij")
    produkt = None
    for i in range(n):
        T = np.zeros((R * R, R * R))
        wahl = tab == zeilen[i]
        T[ia[wahl] * R + ib[wahl], ib[wahl] * R + ic[wahl]] = 1.0
        produkt = T if produkt is None else produkt @ T
    return int(round(float(np.trace(produkt))))
