"""Randfälle (DEMO-PLAYBOOK §12) und Einheiten: Eingaben der Kernroutinen, Entartungen der Instanz, Wirkung jeder abschaltbaren Variante (Zweig-Test)."""

import numpy as np
import pytest
from conftest import feld, schritt_def

import vrg_enum as E
import vrg_life as L
import vrg_loeser as S
import vrg_modell as M
import vrg_transfer as T
from vrg_rng import SplitMix64


def test_torus_mit_n_kleiner_3_wird_abgelehnt():
    """n = 2: nur drei verschiedene Nachbarn je Zelle (die Nachbarn überlappen), also kein Torus der Regel; n = 1 und 0 erst recht."""
    for n in (0, 1, 2):
        with pytest.raises(ValueError):
            L.schritt(np.zeros((n, n), dtype=np.int8))
    with pytest.raises(ValueError):
        M.nachbarn(2)
    with pytest.raises(ValueError):
        S.suche_vorgaenger(np.zeros((2, 2), dtype=np.int8))


def test_ungueltige_eingaben():
    with pytest.raises(ValueError):
        L.schritt(np.zeros((3, 4), dtype=np.int8))                  # nicht quadratisch
    with pytest.raises(ValueError):
        L.schritt(np.full((3, 3), 2))                               # kein 0/1-Feld
    with pytest.raises(ValueError):
        L.zufallszustand(SplitMix64(1), 4, 1.5)
    with pytest.raises(ValueError):
        E.schritt_codes([0], 6)                                     # Aufzählung nur bis n = 5
    with pytest.raises(ValueError):
        E.vorgaenger_aufzaehlen(np.zeros((5, 5), dtype=np.int8))


def test_acht_verschiedene_nachbarn_ab_n_3():
    for n, erwartet in ((3, 8), (4, 8), (5, 8), (8, 8)):
        assert all(len(set(v)) == erwartet for v in M.nachbarn(n).values())
    alle = {(i, j) for i in range(3) for j in range(3)}
    assert all(set(v) == alle - {k} for k, v in M.nachbarn(3).items())          # 3×3-Torus = vollständiger Graph K9


def test_leerer_zustand_302_vorgaenger_auf_3x3_und_alles_lebend_84():
    assert len(E.vorgaenger_aufzaehlen(np.zeros((3, 3), dtype=np.int8))) == 302
    assert len(E.vorgaenger_aufzaehlen(np.ones((3, 3), dtype=np.int8))) == 84
    assert T.vorgaenger_zahl(np.zeros((3, 3), dtype=np.int8)) == 302
    assert T.vorgaenger_zahl(np.ones((3, 3), dtype=np.int8)) == 84


def test_leerer_zustand_9628_vorgaenger_auf_4x4():
    assert len(E.vorgaenger_aufzaehlen(np.zeros((4, 4), dtype=np.int8))) == T.vorgaenger_zahl(np.zeros((4, 4), dtype=np.int8))
    assert T.vorgaenger_zahl(np.zeros((4, 4), dtype=np.int8)) == 9628


def test_leere_und_volle_zustaende_n_3_bis_6():
    """Der leere Zustand hat immer einen Vorgänger (sich selbst); der volle hat einen oder ist ein Garten Eden, und jedes gefundene x erzeugt y nach der Definition."""
    for n in (3, 4, 5, 6):
        leer = S.suche_vorgaenger(np.zeros((n, n), dtype=np.int8), "tabelle", 20.0)
        assert leer.ausgang == S.GEFUNDEN and np.array_equal(schritt_def(leer.x), np.zeros((n, n)))
        voll = S.suche_vorgaenger(np.ones((n, n), dtype=np.int8), "tabelle", 20.0)
        assert voll.ausgang in (S.GEFUNDEN, S.KEIN_VORGAENGER)
        if voll.ausgang == S.GEFUNDEN:
            assert np.array_equal(schritt_def(voll.x), np.ones((n, n)))
    assert S.suche_vorgaenger(np.ones((3, 3), dtype=np.int8), "tabelle", 20.0).ausgang == S.GEFUNDEN      # 84 Vorgänger (Handwert)


def test_dichte_null_und_eins():
    rng = SplitMix64(3)
    assert L.zufallszustand(rng, 5, 0.0).sum() == 0
    assert L.zufallszustand(rng, 5, 1.0).sum() == 25
    for n in (3, 4, 5):
        # p = 0: der Anteil ohne Vorgänger ist 0 (der leere Zustand hat sich selbst als Vorgänger), p = 1: Anteil des vollen Zustands
        bild, Ek = E.gaerten_nach_zahl(n)
        assert E.anteil_ohne_vorgaenger(Ek, n * n, 0.0) == 0.0
        voll_ohne = int(Ek[n * n])
        assert E.anteil_ohne_vorgaenger(Ek, n * n, 1.0) == float(voll_ohne)


def test_gleicher_zufalls_seed_gleicher_zustand_und_andere_seeds_andere():
    a = L.zufallszustand(SplitMix64(5), 6, 0.5)
    assert np.array_equal(a, L.zufallszustand(SplitMix64(5), 6, 0.5))
    assert not all(np.array_equal(a, L.zufallszustand(SplitMix64(s), 6, 0.5)) for s in range(6, 12))


def test_paartabellen_sind_disjunkt_und_vollstaendig():
    z1, z0 = M.erlaubte_paare(1), M.erlaubte_paare(0)
    assert len(z1) == 3 and len(z0) == 15 and not (z1 & z0) and len(z1 | z0) == 18


def test_zweig_aufbauten_unterscheiden_sich_in_den_konflikten_nicht_im_ausgang():
    """Zweig-Test: „tabelle“ und „onehot“ bauen verschiedene Modelle (verschiedene Konfliktzahlen auf mindestens einem Zustand), liefern aber denselben Ausgang."""
    unterschied = 0
    for r in range(6):
        y = L.zufallszustand(SplitMix64(40 + r), 6, 0.4)
        a, b = S.suche_vorgaenger(y, "tabelle", 20.0), S.suche_vorgaenger(y, "onehot", 20.0)
        assert a.ausgang == b.ausgang
        unterschied += a.aufwand != b.aufwand
    assert unterschied >= 1


def test_zweig_konfliktgrenze_aendert_das_ergebnis():
    y = L.zufallszustand(SplitMix64(21_850_000), 8, 0.5)
    offen = S.suche_vorgaenger(y, "tabelle", 20.0)
    assert offen.ausgang in (S.GEFUNDEN, S.KEIN_VORGAENGER) and offen.aufwand > 100
    assert S.suche_vorgaenger(y, "tabelle", 20.0, grenze_aufwand=50).ausgang == S.UNBEKANNT


def test_fehlende_bibliothek_wird_gemeldet_nicht_geworfen(monkeypatch):
    monkeypatch.setattr(S, "cpsat_vorhanden", lambda: False)
    monkeypatch.setattr(S, "highs_vorhanden", lambda: False)
    for aufbau in ("tabelle", "highs"):
        r = S.suche_vorgaenger(feld(3, (0, 0)), aufbau)
        assert r.ausgang == S.FEHLT and r.x is None and r.aufwand is None


def test_vorwaertsprobe_erkennt_falsche_vorgaenger():
    y = L.schritt(feld(4, (0, 0), (0, 1), (1, 0), (1, 1)))
    assert S.vorwaertsprobe(feld(4, (0, 0), (0, 1), (1, 0), (1, 1)), y)
    assert not S.vorwaertsprobe(feld(4, (0, 0)), y)


def test_p_halb_und_exakte_anteile_auf_3x3_nicht_monoton():
    from fractions import Fraction

    _, Ek = E.gaerten_nach_zahl(3)
    a = lambda p: E.anteil_ohne_vorgaenger_exakt(Ek, 9, p)    # noqa: E731
    assert a(Fraction(1, 4)) > a(Fraction(1, 2)) > a(Fraction(9, 20))   # 0,808 > 0,750 > 0,735: nicht monoton in p
