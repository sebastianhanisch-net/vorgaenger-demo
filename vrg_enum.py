"""Aufzählung aller Zustände kleiner Tori (n = 3, 4, 5): Bild von F, Gärten Eden (Zustände ohne Vorgänger), Vorgänger eines Zustands.

Bitparallel: ein Zustand ist eine ganze Zahl (Bit i·n + j = Zelle (i, j)); ein uint32-Feld hält viele Zustände, und der Schritt rechnet auf Bitebenen
(Volladdierer über die acht Nachbarn) für alle Zustände zugleich. Das ist eine andere Bauart als `vrg_life.schritt` (np.roll); `tests/test_oracle_aufzaehlung.py`
prüft beide gegeneinander und gegen die Definition. Der 5×5-Torus (33 554 432 Zustände) braucht rund 3 s, die App friert ihn ein (data/vrg_tables.json)."""

import math
from fractions import Fraction

import numpy as np

CHUNK = 1 << 21
N_MAX_AUFZAEHLUNG = 5          # 2^25 Zustände passen in uint32; n = 6 hätte 2^36


def _verschiebungen(n: int):
    """Zeilen- und Spaltenverschiebung mit Umlauf für Zustände in der Bitdarstellung (Zeilen zuerst)."""
    notlast = last = first = notfirst = 0
    for i in range(n):
        for j in range(n):
            b = 1 << (i * n + j)
            if j == n - 1:
                last |= b
            else:
                notlast |= b
            if j == 0:
                first |= b
            else:
                notfirst |= b
    full = (1 << (n * n)) - 1
    u = np.uint32

    def zeile(x, d):
        if d == 0:
            return x
        if d == 1:
            return ((x >> u(n)) | (x << u(n * (n - 1)))) & u(full)
        return ((x << u(n)) | (x >> u(n * (n - 1)))) & u(full)

    def spalte(x, d):
        if d == 0:
            return x
        if d == 1:
            return ((x >> u(1)) & u(notlast)) | ((x << u(n - 1)) & u(last))
        return ((x << u(1)) & u(notfirst)) | ((x >> u(n - 1)) & u(first))

    return zeile, spalte, full


def _volladdierer(a, b, c):
    return a ^ b ^ c, (a & b) | (c & (a ^ b))


def schritt_codes(codes, n: int):
    """F für ein uint32-Feld von Zuständen (Bitebenen): Summe der acht Nachbarn als 4-Bit-Zahl, dann s = 3 oder (lebend und s = 2)."""
    if not 3 <= n <= N_MAX_AUFZAEHLUNG:
        raise ValueError(f"Aufzählung nur für n = 3 bis {N_MAX_AUFZAEHLUNG}")
    zeile, spalte, full = _verschiebungen(n)
    x = np.asarray(codes, dtype=np.uint32)
    nb = [spalte(zeile(x, dr), dc) for dr in (0, 1, -1) for dc in (0, 1, -1) if dr or dc]
    s1, c1 = _volladdierer(nb[0], nb[1], nb[2])
    s2, c2 = _volladdierer(nb[3], nb[4], nb[5])
    s3, c3 = nb[6] ^ nb[7], nb[6] & nb[7]
    t0, k0 = _volladdierer(s1, s2, s3)
    u1, d1 = _volladdierer(c1, c2, c3)
    v1, d2 = u1 ^ k0, u1 & k0
    hoch = ~((d1 ^ d2) | (d1 & d2))          # Bits 2 und 3 der Summe sind null: s liegt in 0 bis 3
    return ((t0 & v1 & hoch) | (x & ~t0 & v1 & hoch)) & np.uint32(full)


def code_von(x) -> int:
    """Zustand als Ganzzahl (Bit i·n + j = Zelle (i, j))."""
    a = np.asarray(x)
    n = a.shape[0]
    return int(sum(int(a[i, j]) << (i * n + j) for i in range(n) for j in range(n)))


def feld_von(code: int, n: int) -> np.ndarray:
    return np.array([[(code >> (i * n + j)) & 1 for j in range(n)] for i in range(n)], dtype=np.int8)


def _popcount(idx, N):
    return ((idx[:, None] >> np.arange(N)) & 1).sum(axis=1)


def bild_feld(n: int) -> np.ndarray:
    """Bool-Feld über alle 2^(n²) Zustände: True, wenn der Zustand im Bild von F liegt (also einen Vorgänger hat)."""
    total = 1 << (n * n)
    gesehen = np.zeros(total, dtype=bool)
    for s in range(0, total, CHUNK):
        gesehen[schritt_codes(np.arange(s, min(s + CHUNK, total), dtype=np.uint32), n)] = True
    return gesehen


def gaerten_nach_zahl(n: int, gesehen: np.ndarray | None = None):
    """(Zahl der Zustände im Bild von F, Feld E mit E[k] = Zahl der Gärten Eden mit genau k lebenden Zellen), Aufzählung aller 2^(n²) Zustände."""
    N, total = n * n, 1 << (n * n)
    gesehen = bild_feld(n) if gesehen is None else gesehen
    E = np.zeros(N + 1, dtype=np.int64)
    for s in range(0, total, CHUNK):
        idx = np.nonzero(~gesehen[s:min(s + CHUNK, total)])[0].astype(np.int64) + s
        if len(idx):
            E += np.bincount(_popcount(idx, N), minlength=N + 1)
    return int(gesehen.sum()), E


def vorgaenger_aufzaehlen(y, n: int | None = None) -> list[int]:
    """Alle Vorgänger (als Zahlen, aufsteigend) eines Zustands y auf dem n×n-Torus, n = 3 oder 4, durch Aufzählung aller Zustände."""
    y = np.asarray(y)
    n = y.shape[0] if n is None else n
    if n > 4:
        raise ValueError("Aufzählen aller Vorgänger nur für n = 3, 4 (n = 5: siehe `vrg_transfer`)")
    alle = np.arange(1 << (n * n), dtype=np.uint32)
    return [int(c) for c in np.nonzero(schritt_codes(alle, n) == np.uint32(code_von(y)))[0]]


def anteil_ohne_vorgaenger(E, N: int, p) -> float:
    """Anteil der Gärten Eden unter Bernoulli(p)-Zuständen: Summe über k von E[k]·p^k·(1−p)^(N−k)."""
    return float(sum(int(e) * p ** k * (1.0 - p) ** (N - k) for k, e in enumerate(E)))


def anteil_ohne_vorgaenger_exakt(E, N: int, p: Fraction) -> Fraction:
    """Dasselbe in exakter Bruchrechnung (p als Bruch)."""
    return sum(Fraction(int(e)) * p ** k * (1 - p) ** (N - k) for k, e in enumerate(E))


def zustaende_mit_k_lebenden(N: int, k: int) -> int:
    return math.comb(N, k)
