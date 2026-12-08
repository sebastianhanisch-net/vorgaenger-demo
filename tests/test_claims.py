"""Jede Zahl der README (Abschnitt „Befunde“) und der Verdikte, nachgerechnet über dieselben Auswertungsfunktionen wie in der App.

Die Zahlen der Aufzählung sind exakt (kein Zufall). Die Messzahlen stehen in `data/vrg_tables.json` (eingefroren, Erzeuger `tools/vrg_make_tables.py`);
dort wird nichts mit der Wanduhr verglichen: Löser-Ausgänge und Konflikte (bei festem Zufalls-Seed des Lösers deterministisch) stehen exakt, Sekunden nur als Größenordnung.
Dass die Rohdaten die Tabelle ergeben und eine Stichprobe der Zustände denselben Ausgang gibt, prüft `tests/test_tabellen.py`."""

import math

import pytest

import vrg_constants as C
import vrg_evaluation as ev

T = ev.tabellen()


def _z(liste, **kw):
    z = ev.zelle(T[liste], **kw)
    assert z is not None, kw
    return z


# ------------------------------------------------------------------------------------------------------------------ B1: Aufzählung
def test_aufzaehlung_zahlen():
    erwartet = {3: (512, 128, 384), 4: (65_536, 17_879, 47_657), 5: (33_554_432, 8_520_996, 25_033_436)}
    for n, (alle, bild, ohne) in erwartet.items():
        z = T["exakt"][str(n)]
        assert (z["zustaende"], z["bild"], z["gaerten"]) == (alle, bild, ohne)
        assert sum(z["E"]) == ohne
    assert [round(T["exakt"][str(n)]["gaerten"] / T["exakt"][str(n)]["zustaende"], 3) for n in (3, 4, 5)] == [0.75, 0.727, 0.746]


def test_exakter_anteil_bei_bernoulli_p():
    tab = {0.1: (0.605, 0.140, 0.0029), 0.3: (0.788, 0.485, 0.251), 0.5: (0.750, 0.727, 0.746), 0.7: (0.886, 0.843, 0.945)}
    for p, werte in tab.items():
        for n, w in zip((3, 4, 5), werte):
            assert round(ev.anteil_exakt(n, p), 4 if w < 0.01 else 3) == w, (n, p)


def test_p_halb_exakt_und_nicht_monoton_in_p_und_n():
    assert [ev.p_halb_exakt(n) for n in (3, 4, 5)] == [0.08, 0.31, 0.40]
    assert round(ev.anteil_exakt(3, 0.25), 3) == 0.808 and round(ev.anteil_exakt(3, 0.45), 3) == 0.735          # 3×3 nicht monoton in p
    assert all(ev.anteil_exakt(4, a / 20) < ev.anteil_exakt(4, (a + 1) / 20) for a in range(1, 11))              # 4×4 wächst auf dem Raster 0,05 bis 0,55
    assert next(i / 20 for i in range(1, 20) if ev.anteil_exakt(5, i / 20) >= 0.9) == 0.65
    assert ev.richtung([ev.anteil_exakt(n, 0.5) for n in (3, 4, 5)]) == "ist nicht monoton in n"
    assert ev.richtung([ev.anteil_exakt(n, 0.1) for n in (3, 4, 5)]) == "sinkt mit n"


# ------------------------------------------------------------------------------------------------------------------ B3: Anteil gegen p
def test_anteil_ohne_vorgaenger_gegen_p_n6_bis_8():
    erwartet = {(6, 0.2): (10, 150), (6, 0.3): (40, 150), (6, 0.4): (118, 150), (6, 0.5): (134, 150), (6, 0.6): (149, 150),
                (7, 0.2): (1, 100), (7, 0.3): (35, 100), (7, 0.4): (74, 100), (7, 0.5): (95, 100), (7, 0.6): (99, 100),
                (8, 0.3): (18, 60), (8, 0.4): (39, 60), (8, 0.5): (58, 60)}
    for (n, p), (ohne, m) in erwartet.items():
        z = _z("pgrid", n=n, p=p)
        assert (z["ohne"], z["m"], z["unbekannt"], z["probe_fehler"]) == (ohne, m, 0, 0), (n, p)
    assert sum(z["m"] for z in T["pgrid"]) == 9 * 150 + 9 * 100 + 5 * 60 == 2550
    assert sum(z["unbekannt"] for z in T["pgrid"]) == 0 and sum(z["probe_fehler"] for z in T["pgrid"]) == 0


def test_p_halb_gemessen_und_ueber_neun_zehntel():
    ue = T["pgrid_auswertung"]["je_n"]
    assert [round(ue[str(n)]["p_halb"], 2) for n in (6, 7, 8)] == [0.34, 0.34, 0.35]
    assert [ue[str(n)]["erst_ueber_09"] for n in (6, 7, 8)] == [0.55, 0.5, 0.5]
    assert ev.richtung([v for _, v in ev.p_halb_alle()]) == "ist nicht monoton in n"
    assert "n = 4: 0,31, n = 5: 0,40, n = 6: 0,34, n = 7: 0,34, n = 8: 0,35" in ev.p_halb_text()


def test_dichte_0_1_zaehlungen_und_obergrenzen():
    erwartet = {6: 350, 7: 200, 8: 200, 9: 100, 10: 100, 12: 100, 14: 100}
    for z in T["p01"]:
        assert z["m"] == erwartet[z["n"]] and z["ohne"] == 0 and z["unbekannt"] == 0
        assert z["obergrenze95"] == pytest.approx(1 - 0.05 ** (1 / z["m"]))
    assert [ev.prozent(z["obergrenze95"]) for z in T["p01"]] == ["0,9 %", "1,5 %", "1,5 %", "3,0 %", "3,0 %", "3,0 %", "3,0 %"]
    assert round(ev.anteil_exakt(4, 0.1), 3) == 0.140 and round(ev.anteil_exakt(5, 0.1), 4) == 0.0029


# ------------------------------------------------------------------------------------------------------------------ B4: Aufwand nach Ausgang
def test_beweis_teurer_als_suche_zaehlung():
    b = T["pgrid_auswertung"]["beweis_teurer"]
    assert {n: (b[n]["beweis_teurer"], b[n]["zellen"]) for n in b} == {"6": (8, 8), "7": (5, 5), "8": (3, 3)}
    assert ev.beweis_teurer_text() == "n = 6: 8 von 8; n = 7: 5 von 5; n = 8: 3 von 3"
    # unabhängig aus den Zellen nachgezählt
    for n in (6, 7, 8):
        zellen = [z for z in T["pgrid"] if z["n"] == n and z["gefunden"] >= 10 and z["ohne"] >= 10]
        assert len(zellen) == b[str(n)]["zellen"] and all(z["konf_med_ohne"] > z["konf_med_mit"] for z in zellen)
    z = _z("pgrid", n=8, p=0.3)
    assert (round(z["konf_med_ohne"]), round(z["konf_med_mit"])) == (14_508, 1_741)


def test_n6_bereiche_und_flacher_gipfel():
    pl = T["pgrid_auswertung"]["plateau_n6"]
    z = pl["zellen"]
    assert [round(z[k]["median"]) for k in ("0.35", "0.4", "0.45")] == [1218, 1286, 1179]
    assert [(round(z[k]["lo"]), round(z[k]["hi"])) for k in ("0.35", "0.4", "0.45")] == [(1136, 1348), (1194, 1354), (1054, 1249)]
    assert pl["ueberlappen_paarweise"] is True and pl["gipfel"] is True
    assert round(z["0.4"]["anteil_groesster"], 3) == 0.746
    assert "flacher Gipfel" in ev.plateau_text() and "74,6 %" in ev.plateau_text()
    assert {n: (v["p"], round(v["median"])) for n, v in T["pgrid_auswertung"]["maximum_median"].items()} == {"6": (0.4, 1286), "7": (0.4, 4246), "8": (0.4, 9052)}


def test_highs_stimmt_mit_cpsat_ueberein():
    h = T["pgrid_auswertung"]["highs_vergleich"]
    assert (h["verglichen"], h["abweichend"], h["highs_unbekannt"]) == (90, 0, 0)


# ------------------------------------------------------------------------------------------------------------------ B7: Aufwand gegen n
def test_aufwand_gegen_n():
    med = {z["n"]: round(z["konf_med_alle"]) for z in T["aufwand"]}
    assert med == {4: 122, 5: 401, 6: 1025, 7: 3563, 8: 6560, 9: 14_743, 10: 19_939}
    w = T["aufwand_wachstum"]
    assert round(w["n4_bis_n10"], 2) == 2.34 and round(w["n5_bis_n10"], 2) == 2.18
    assert w["n4_bis_n10"] == pytest.approx((19_939.0 / 121.5) ** (1 / 6))
    z10 = _z("aufwand", n=10)
    assert (z10["gefunden"], z10["ohne"], z10["unbekannt"], z10["m"]) == (0, 15, 0, 15) and round(z10["sek_med"], 1) == 12.8
    z9 = _z("aufwand", n=9)
    assert (z9["gefunden"], z9["ohne"], z9["unbekannt"], z9["m"]) == (1, 14, 0, 15)
    assert [z["m"] for z in T["aufwand"]] == [30, 30, 150, 100, 60, 15, 15]
    assert all(z["unbekannt"] == 0 for z in T["aufwand"])


# ------------------------------------------------------------------------------------------------------------------ B5: Kodierung
def test_kodierung_und_loeser():
    erwartet = {6: ((917, 0.17), (1327, 0.40), (662, 1.12), (0, 0, 0)),
                7: ((3662, 0.75), (3802, 3.56), (2996, 3.90), (0, 0, 0)),
                8: ((8510, 3.09), (8152, 19.02), (9778, 14.53), (0, 2, 1))}
    for n, (tab, one, hi, unb) in erwartet.items():
        z = _z("kodierung", n=n)
        assert z["abweichungen"] == 0
        for name, (k, s) in zip(("tabelle", "onehot", "highs"), (tab, one, hi)):
            assert math.isclose(round(z[name]["konf_med"]), k, abs_tol=1), (n, name)
            assert round(z[name]["sek_med"], 2) == s, (n, name)
        assert (z["tabelle"]["unbekannt"], z["onehot"]["unbekannt"], z["highs"]["unbekannt"]) == unb
    assert [z["m"] for z in T["kodierung"]] == [20, 20, 10]
    z8 = _z("kodierung", n=8)
    assert z8["onehot"]["sek_med"] / z8["tabelle"]["sek_med"] > 5 and abs(z8["onehot"]["konf_med"] - z8["tabelle"]["konf_med"]) / z8["tabelle"]["konf_med"] < 0.1


# ------------------------------------------------------------------------------------------------------------------ B6: Bild gegen Zufallszustand
def test_bild_gegen_zufallszustand_n8():
    erwartet = {0.1: (0.029, 40, 0), 0.3: (0.332, 923, 4402), 0.5: (0.277, 350, 1615), 0.7: (0.056, 20, 19)}
    for q, (dichte, konf_bild, konf_zufall) in erwartet.items():
        z = _z("planted", n=8, q=q)
        assert round(z["y_dichte_mittel"], 3) == dichte
        assert (z["bild"]["gefunden"], z["bild"]["m"], z["bild"]["unbekannt"]) == (40, 40, 0)
        if q != 0.1:
            assert (round(z["bild"]["konf_med_alle"]), round(z["zufall"]["konf_med_alle"])) == (konf_bild, konf_zufall)
    z = _z("planted", n=8, q=0.3)
    assert (z["zufall"]["gefunden"], z["zufall"]["ohne"], z["zufall"]["unbekannt"]) == (30, 10, 0)
    z = _z("planted", n=8, q=0.5)
    assert (z["zufall"]["gefunden"], z["zufall"]["ohne"], z["zufall"]["unbekannt"]) == (34, 6, 0)
    assert all(_z("planted", n=8, q=q)["zufall"]["ohne"] == 0 for q in (0.1, 0.7))


def test_bild_kleiner_in_vier_von_fuenf_zellen_und_n10():
    zellen = [e for e in T["planted"] if "bild" in e and "zufall" in e]
    assert len(zellen) == 5 and sum(e["bild"]["konf_med_alle"] < e["zufall"]["konf_med_alle"] for e in zellen) == 4
    assert "kleiner in 4 von 5 Zellen" in ev.verdict_planted(30)[1]
    z = _z("planted", n=10, q=0.3)
    assert round(z["y_dichte_mittel"], 3) == 0.351
    assert (z["bild"]["gefunden"], z["bild"]["m"]) == (16, 16)
    assert (z["zufall"]["gefunden"], z["zufall"]["ohne"], z["zufall"]["unbekannt"], z["zufall"]["m"]) == (5, 9, 2, 16)
    assert round(z["zufall"]["konf_med_alle"]) == 30_890


def test_n14_bilder_loesbar_aber_nicht_immer_in_30_s_gefunden():
    z3, z5 = _z("planted", n=14, q=0.3), _z("planted", n=14, q=0.5)
    assert (z3["bild"]["gefunden"], z3["bild"]["unbekannt"], z3["bild"]["m"]) == (10, 2, 12)
    assert (z5["bild"]["gefunden"], z5["bild"]["unbekannt"], z5["bild"]["m"]) == (12, 0, 12)
    assert z3["bild"]["ohne"] == 0 and z5["bild"]["ohne"] == 0                      # ein Bild hat immer einen Vorgänger: nie „kein Vorgänger“


# ------------------------------------------------------------------------------------------------------------------ B8: große n
def test_grosse_n_unbekannt():
    erwartet = {(12, 0.3): (8, 0, 4, 12, 1301), (12, 0.5): (0, 1, 11, 12, 774), (14, 0.3): (6, 0, 4, 10, 924), (14, 0.5): (0, 0, 10, 10, 533)}
    for (n, p), (g, o, u, m, kps) in erwartet.items():
        z = _z("gross", n=n, p=p)
        assert (z["gefunden"], z["ohne"], z["unbekannt"], z["m"], round(z["konf_je_sek"])) == (g, o, u, m, kps), (n, p)
        assert z["probe_fehler"] == 0
    assert ev.gross_zaehlung() == "p = 0,3: 8 von 22; p = 0,5: 21 von 22"
    assert "n = 12, p = 0,5: 11 von 12" in ev.verdict_gross()[1]


# ------------------------------------------------------------------------------------------------------------------ Meta und Verdikte
def test_messbedingungen_stehen_in_der_datei():
    m = T["meta"]
    assert m["zeitgrenze"] == C.TLIM_TABELLEN == 30.0 and m["faeden"] == 1 and m["loeser_zufalls_seed"] == 0
    assert m["ortools"] == "9.15.6755" and m["highspy"] == "1.16.1"


def test_zustandszahlen_der_messungen():
    """Gesamtzahl der gelösten Zufallszustände, die die README nennt: pgrid 2550, p01 1150, aufwand ohne pgrid-Zellen 90, kodierung 50 je 3 Aufbauten (nur als Zustände), planted und gross."""
    zaehl = {"pgrid": sum(z["m"] for z in T["pgrid"]), "p01": sum(z["m"] for z in T["p01"]), "aufwand_neu": sum(z["m"] for z in T["aufwand"] if z["n"] in (4, 5, 9, 10)),
             "kodierung": sum(z["m"] for z in T["kodierung"]), "gross": sum(z["m"] for z in T["gross"]),
             "planted": sum(e["bild"]["m"] + (e["zufall"]["m"] if "zufall" in e else 0) for e in T["planted"])}
    assert zaehl == {"pgrid": 2550, "p01": 1150, "aufwand_neu": 90, "kodierung": 50, "gross": 44, "planted": 160 + 160 + 16 + 16 + 12 + 12}


def test_verdikt_p10_nennt_ausnahmen_nicht_als_beweis():
    art, text = ev.verdict_dichte(10)
    assert art == "info" and text.startswith("Bei p = 0,10 sind Zustände ohne Vorgänger auf dem 4×4-Torus nicht selten (14,0 %, exakt), auf dem 5×5-Torus selten (0,29 %, exakt) "
                                             "und in den Stichproben größerer Tori nicht aufgetreten.")
    assert "0 von 350" in text and "0 unbekannt" in text and "4×4 exakt 14,0 %" in text and "5×5 exakt 0,29 %" in text
    assert "keine Beweise" in text
