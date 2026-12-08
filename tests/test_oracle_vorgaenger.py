"""Orakel-Tests (DEMO-PLAYBOOK §12): jede Kernroutine gegen einen anderen Rechenweg, bestätigt gegen die Definition.

* Vorwärtsschritt `vrg_life.schritt` (np.roll) gegen die Schleifen-Definition (conftest.schritt_def) und gegen `scipy.signal.convolve2d` mit Umlauf.
* Bitparallele Aufzählung `vrg_enum` (Bitebenen) gegen den np.roll-Schritt und die Definition; Bild, Gärten Eden und Vorgängerzahlen gegen Handwerte der 3×3-Rechnung (Handbeispiel A).
* Zeilen-Transfermatrix `vrg_transfer` gegen die Aufzählung (Zahl der Vorgänger).
* Löser: Ausgang gegen die Aufzählung (der Löser sieht die Aufzählung nie); jedes gefundene x durch die Schleifen-Definition geprüft, nicht durch den Löser.
Die Handbeispiele stammen aus zellularautomaten-planung/handbeispiele_08.py (von Hand rechenbar: auf dem 3×3-Torus hängt der Schritt nur von der Zahl k lebender Zellen ab)."""

import math

import numpy as np
import pytest
from conftest import feld, schritt_def

import vrg_enum as E
import vrg_life as L
import vrg_loeser as S
import vrg_transfer as T
from vrg_rng import SplitMix64


def _zufall(n, p, seed):
    return L.zufallszustand(SplitMix64(seed), n, p)


# ------------------------------------------------------------------------------------------------------------ Vorwärtsschritt
@pytest.mark.parametrize("n", [3, 4, 5, 6, 7, 9])
def test_schritt_gleich_definition_zufallszustaende(n):
    for r in range(40):
        x = _zufall(n, [0.2, 0.4, 0.6][r % 3], 1000 * n + r)
        assert np.array_equal(L.schritt(x), schritt_def(x)), (n, r)


def test_schritt_gleich_faltung_mit_umlauf():
    convolve2d = pytest.importorskip("scipy.signal").convolve2d
    k8 = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]])
    for n in (3, 4, 6, 8):
        for r in range(15):
            x = _zufall(n, 0.4, 77 * n + r)
            s = convolve2d(x, k8, mode="same", boundary="wrap")
            assert np.array_equal(L.schritt(x), ((s == 3) | ((x == 1) & (s == 2))).astype(np.int8)), (n, r)


def test_bitparalleler_schritt_gleich_np_roll_und_definition():
    for n in (3, 4):
        codes = np.arange(1 << (n * n), dtype=np.uint32)
        nach = E.schritt_codes(codes, n)
        for c in range(0, 1 << (n * n), 97 if n == 4 else 1):
            assert int(nach[c]) == E.code_von(schritt_def(E.feld_von(c, n))), (n, c)
    for r in range(60):
        x = _zufall(5, 0.45, 5000 + r)
        assert int(E.schritt_codes(np.array([E.code_von(x)], dtype=np.uint32), 5)[0]) == E.code_von(L.schritt(x))


# ------------------------------------------------------------------------------------------------------------ Handbeispiel A (3×3)
def test_3x3_bild_gaerten_und_vorgaengerzahlen_wie_von_hand():
    codes = np.arange(512, dtype=np.uint32)
    nach = E.schritt_codes(codes, 3)
    bild = set(int(v) for v in nach)
    assert bild == {0, 511} | {c for c in range(512) if bin(c).count("1") == 4}        # Hand: k = 3 gibt „alles lebend“, k = 4 gibt x selbst, sonst leer
    assert len(bild) == 2 + math.comb(9, 4) == 128 and 512 - len(bild) == 384
    zaehl = np.bincount(nach, minlength=512)
    assert zaehl[511] == math.comb(9, 3) == 84
    assert zaehl[0] == 512 - math.comb(9, 3) - math.comb(9, 4) == 302
    assert all(zaehl[c] == 1 for c in range(512) if bin(c).count("1") == 4)
    assert int(zaehl.sum()) == 512                                                          # jeder Zustand hat genau einen Nachfolger
    fix = [c for c in range(512) if int(nach[c]) == c]
    assert len(fix) == 127                                                                  # 126 Zustände mit k = 4 und der leere
    assert max(_einschwing(int(c), nach) for c in range(512)) == 2


def _einschwing(c, nach):
    t = 0
    while int(nach[c]) != c:
        c, t = int(nach[c]), t + 1
    return t


def test_aufzaehlung_anteile_bei_dichte():
    """Handwert: die Gärten Eden nach Zahl k lebender Zellen auf dem 3×3-Torus; Anteil gegen die Summe über alle 512 Zustände (exakte Brüche)."""
    from fractions import Fraction

    bild, Ek = E.gaerten_nach_zahl(3)
    assert bild == 128 and int(Ek.sum()) == 384
    nach = E.schritt_codes(np.arange(512, dtype=np.uint32), 3)
    im_bild = np.zeros(512, dtype=bool)
    im_bild[nach] = True
    for p in (Fraction(1, 10), Fraction(3, 10), Fraction(1, 2)):
        direkt = sum(p ** bin(c).count("1") * (1 - p) ** (9 - bin(c).count("1")) for c in range(512) if not im_bild[c])
        assert E.anteil_ohne_vorgaenger_exakt(Ek, 9, p) == direkt


def test_4x4_aufzaehlung_gegen_definition_und_gaerten():
    bild, Ek = E.gaerten_nach_zahl(4)
    assert (bild, int(Ek.sum())) == (17879, 47657)
    zuf = np.random.default_rng(8).integers(0, 1 << 16, size=300)
    nach = E.schritt_codes(zuf.astype(np.uint32), 4)
    for c, d in zip(zuf, nach):
        assert int(d) == E.code_von(schritt_def(E.feld_von(int(c), 4)))
    assert E.gaerten_nach_zahl(4)[1].tolist()[0] == 0                                        # der leere Zustand hat Vorgänger (er selbst)


# ------------------------------------------------------------------------------------------------------------ Transfermatrix
def test_transfer_gleich_aufzaehlung_3x3_alle_zustaende():
    tab = T.zeilentabelle(3)
    zaehl = np.bincount(E.schritt_codes(np.arange(512, dtype=np.uint32), 3), minlength=512)
    assert all(T.vorgaenger_zahl(E.feld_von(c, 3), tab) == int(zaehl[c]) for c in range(512))


def test_transfer_gleich_aufzaehlung_4x4_stichprobe():
    tab = T.zeilentabelle(4)
    alle = np.arange(1 << 16, dtype=np.uint32)
    nach = E.schritt_codes(alle, 4)
    zaehl = np.bincount(nach, minlength=1 << 16)
    rng = np.random.default_rng(80)
    mit = ohne = 0
    for t in range(200):
        c = int(nach[int(rng.integers(0, 1 << 16))]) if t % 2 else int(rng.integers(0, 1 << 16))
        z = T.vorgaenger_zahl(E.feld_von(c, 4), tab)
        assert z == int(zaehl[c]), c
        mit, ohne = mit + (z > 0), ohne + (z == 0)
    assert mit > 50 and ohne > 50                                                            # beide Fälle kommen vor
    assert T.vorgaenger_zahl(np.zeros((4, 4), dtype=np.int8), tab) == int(zaehl[0])
    assert E.vorgaenger_aufzaehlen(np.zeros((4, 4), dtype=np.int8)) == [int(c) for c in np.nonzero(nach == 0)[0]]


def test_transfer_5x5_existenz_gegen_aufzaehlung(bild5):
    tab = T.zeilentabelle(5)
    rng = np.random.default_rng(81)
    mit = ohne = 0
    for t in range(16):
        c = int(rng.integers(0, 1 << 25))
        z = T.vorgaenger_zahl(E.feld_von(c, 5), tab)
        assert (z > 0) == bool(bild5[c]), c
        mit, ohne = mit + (z > 0), ohne + (z == 0)
    assert mit >= 2 and ohne >= 2


# ------------------------------------------------------------------------------------------------------------ Löser gegen Aufzählung
def test_cpsat_tabelle_alle_512_zustaende_3x3():
    bild = np.zeros(512, dtype=bool)
    bild[E.schritt_codes(np.arange(512, dtype=np.uint32), 3)] = True
    for c in range(512):
        y = E.feld_von(c, 3)
        r = S.suche_vorgaenger(y, "tabelle", 20.0)
        assert r.ausgang == (S.GEFUNDEN if bild[c] else S.KEIN_VORGAENGER), c
        if bild[c]:
            assert np.array_equal(schritt_def(r.x), y)                                       # Schleifen-Definition, nicht der Löser


@pytest.mark.parametrize("aufbau", ["tabelle", "onehot", "highs"])
def test_loeser_ausgang_gegen_aufzaehlung_4x4_stichprobe(aufbau):
    if aufbau == "highs":
        pytest.importorskip("highspy")
    nach = E.schritt_codes(np.arange(1 << 16, dtype=np.uint32), 4)
    bild = np.zeros(1 << 16, dtype=bool)
    bild[nach] = True
    rng = np.random.default_rng(4)
    gesehen = {True: 0, False: 0}
    for t in range(40):
        c = int(nach[int(rng.integers(0, 1 << 16))]) if t % 2 else int(rng.integers(0, 1 << 16))
        y = E.feld_von(c, 4)
        r = S.suche_vorgaenger(y, aufbau, 20.0)
        assert r.ausgang == (S.GEFUNDEN if bild[c] else S.KEIN_VORGAENGER), (aufbau, c)
        gesehen[bool(bild[c])] += 1
        if bild[c]:
            assert np.array_equal(schritt_def(r.x), y) and r.probe_ok
    assert gesehen[True] >= 10 and gesehen[False] >= 10


def test_cpsat_zaehlt_vorgaenger_von_alles_lebend_und_5_lebende_sind_unloesbar():
    from ortools.sat.python import cp_model

    import vrg_modell as M

    modell, x = M.baue_cpsat(np.ones((3, 3), dtype=np.int8), "tabelle")
    loeser = cp_model.CpSolver()
    loeser.parameters.enumerate_all_solutions = True
    loeser.parameters.num_workers = 1

    class Zaehler(cp_model.CpSolverSolutionCallback):
        def __init__(self):
            super().__init__()
            self.n = 0

        def on_solution_callback(self):
            self.n += 1

    z = Zaehler()
    assert loeser.Solve(modell, z) == cp_model.OPTIMAL
    assert z.n == 84                                                                          # Handwert: C(9,3) Zustände mit genau drei lebenden Zellen
    r = S.suche_vorgaenger(feld(3, (0, 0), (0, 1), (0, 2), (1, 0), (1, 1)), "tabelle", 10.0)  # fünf lebende Zellen: nicht im Bild
    assert r.ausgang == S.KEIN_VORGAENGER and r.status_roh == "INFEASIBLE"


def test_bild_hat_immer_einen_vorgaenger():
    """Eigenschaft: y = F(x0) ist lösbar (80 Fälle, n = 3 bis 7, verschiedene Dichten); das gefundene x erzeugt y nach der Schleifen-Definition."""
    for r in range(80):
        n = 3 + r % 5
        x0 = _zufall(n, [0.15, 0.3, 0.5, 0.7][r % 4], 9000 + r)
        y = L.schritt(x0)
        res = S.suche_vorgaenger(y, "tabelle", 20.0)
        assert res.ausgang == S.GEFUNDEN, (n, r)
        assert np.array_equal(schritt_def(res.x), y)


def test_zeitgrenze_und_konfliktgrenze_ergeben_unbekannt_nie_kein_vorgaenger():
    y = _zufall(8, 0.5, 21_000_000 + 100_000 * 8 + 1000 * 50)   # Zustand der Messzelle (n = 8, p = 0,5, r = 0): braucht Tausende Konflikte
    r1 = S.suche_vorgaenger(y, "tabelle", 0.01)
    assert r1.ausgang == S.UNBEKANNT
    r2 = S.suche_vorgaenger(y, "tabelle", 20.0, grenze_aufwand=1)
    assert r2.ausgang == S.UNBEKANNT and r2.aufwand is not None
    assert S.suche_vorgaenger(y, "highs", 0.01).ausgang == S.UNBEKANNT
