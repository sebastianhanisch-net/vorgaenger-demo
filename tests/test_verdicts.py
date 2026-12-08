"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Schwelle der Art und jede Zahl im Text. Ein Verdikt ist eine reine Funktion (Art, Text)."""

import numpy as np
import pytest

import vrg_evaluation as ev
import vrg_loeser as S

X3 = np.zeros((3, 3), dtype=np.int8)


def _erg(ausgang, aufwand=1234, sek=0.123, einheit="Konflikte", probe=True, roh="OPTIMAL", x=X3):
    return S.Ergebnis(ausgang, x if ausgang == S.GEFUNDEN else None, sek, aufwand, einheit, roh, probe if ausgang == S.GEFUNDEN else None)


def test_formatierung_mit_dezimalkomma_und_leerzeichen_als_tausendertrenner():
    assert ev.de(0.5, 2) == "0,50" and ev.de(12.345, 1) == "12,3"
    assert ev.prozent(0.605) == "60,5 %" and ev.prozent(0.0029, 2) == "0,29 %"
    assert ev.tausend(23281) == "23 281" and ev.tausend(126) == "126"
    assert ev.stellen_fuer(0.0029) == 2 and ev.stellen_fuer(0.01) == 1 and ev.stellen_fuer(0.0) == 1


def test_suche_gefunden_ist_nur_mit_bestandener_probe_ein_erfolg():
    kind, text = ev.verdict_suche(_erg(S.GEFUNDEN), 6, 30, "tabelle", 5, 0)
    assert kind == "success" and "Vorgänger gefunden" in text and "1 234 Konflikte" in text and "0,12 s" in text and "alle 36 Zellen" in text
    assert "einen** Vorgänger, nicht alle" in text
    kind, text = ev.verdict_suche(_erg(S.GEFUNDEN, probe=False), 6, 30, "tabelle", 5, 0)
    assert kind == "error" and "Prüfer verletzt" in text
    assert ev.verdict_suche(_erg(S.GEFUNDEN, probe=None), 6, 30, "tabelle", 5, 0)[0] == "error"


def test_suche_kein_vorgaenger_nennt_beweis_und_dichte():
    kind, text = ev.verdict_suche(_erg(S.KEIN_VORGAENGER, 12, roh="INFEASIBLE"), 6, 50, "onehot", 5, 0)
    assert kind == "info" and "Kein Vorgänger" in text and "bewiesen" in text and "12 Konflikte" in text
    assert "n = 6, p = 0,50" in text and "Garten Eden" in text and "CP-SAT, onehot" in text


def test_suche_unbekannt_ist_nie_ein_beweis_und_nennt_die_grenzen():
    kind, text = ev.verdict_suche(_erg(S.UNBEKANNT, 4000, sek=5.01, roh="UNKNOWN"), 8, 40, "tabelle", 5, 0)
    assert kind == "warning" and "Unbekannt" in text and "keine** Aussage" in text and "Zeitgrenze 5 s" in text and "5,0 s" in text
    assert "oder" not in text.split("Zeitgrenze 5 s")[1][:8]
    _, text2 = ev.verdict_suche(_erg(S.UNBEKANNT, 2000), 8, 40, "tabelle", 3, 2000)
    assert "Zeitgrenze 3 s oder 2 000 konflikte" in text2
    _, text3 = ev.verdict_suche(_erg(S.UNBEKANNT, 70, einheit="Knoten"), 8, 40, "highs", 3, 500)
    assert "HiGHS, onehot" in text3 and "500 knoten" in text3


def test_suche_ohne_loeser_ist_ein_fehler_mit_hinweis():
    kind, text = ev.verdict_suche(S.Ergebnis(S.FEHLT, None, 0.0, None, "Konflikte", "ortools nicht installiert", None), 6, 30, "tabelle", 5, 0)
    assert kind == "error" and "nicht zur Verfügung" in text and "ortools nicht installiert" in text


def test_richtung_ueber_n():
    assert ev.richtung([0.1, 0.2, 0.3]) == "steigt mit n" and ev.richtung([0.3, 0.2, 0.1]) == "sinkt mit n"
    assert ev.richtung([0.75, 0.727, 0.746]) == "ist nicht monoton in n"
    assert ev.richtung([0.2, 0.2, 0.3]) == "ist nicht monoton in n"           # Gleichstand ist nicht streng


def test_verdikt_exakt_bei_p_010_und_p_050():
    kind, text = ev.verdict_exakt(10)
    assert kind == "info" and "3×3 60,5 %" in text and "4×4 14,0 %" in text and "5×5 0,29 %" in text and "sinkt mit n" in text
    assert "vollständiger Graph K9" in text and "vier lebenden Zellen" in text
    _, text = ev.verdict_exakt(50)
    assert "3×3 75,0 %" in text and "4×4 72,7 %" in text and "5×5 74,6 %" in text and "nicht monoton in n" in text


def test_verdikt_exakt_in_jeder_reglerstellung_hat_eine_richtung_und_drei_zahlen():
    for p in range(5, 100, 5):
        _, text = ev.verdict_exakt(p)
        assert text.count(" %") >= 3 and ("mit n" in text or "monoton in n" in text), p


def test_verdikt_dichte_nennt_die_zaehlungen_der_tabelle():
    t = ev.tabellen()
    _, text = ev.verdict_dichte(10)
    for z in t["p01"]:
        assert f"{z['n']}×{z['n']} {z['ohne']} von {z['m']}" in text
    assert "keine Beweise" in text and "4×4 exakt 14,0 %" in text
    _, text = ev.verdict_dichte(50)
    for n in (6, 7, 8):
        z = ev.zelle(t["pgrid"], n=n, p=0.5)
        assert f"{n}×{n} {z['ohne']} von {z['m']} gemessenen Zuständen" in text
    _, text = ev.verdict_dichte(95)                                           # keine Messzelle: nur exakte Werte, keine erfundenen
    assert "gemessenen Zuständen" not in text and "exakt" in text


def test_verdikt_gross_nennt_jede_zelle_und_verweigert_den_anteil_ueber_die_entschiedenen():
    kind, text = ev.verdict_gross()
    assert kind == "warning" and "verzerrt" in text and "wird nicht gezeigt" in text
    for z in ev.tabellen()["gross"]:
        assert f"n = {z['n']}, p = {ev.de(z['p'], 1)}: {z['unbekannt']} von {z['m']}" in text


def test_verdikt_aufwand_kodierung_und_eingefroren_enthalten_ihre_zahlen():
    t = ev.tabellen()
    _, text = ev.verdict_aufwand(7.0)
    assert ev.de(t["aufwand_wachstum"]["n4_bis_n10"], 1) in text and "7 µs" in text and "keine Aussage über NP-Schwere" in text
    assert "µs" not in ev.verdict_aufwand(None)[1]
    assert "kein Wachstumsgesetz" in text and "n = 4: 21 von 30, n = 10: 15 von 15" in text
    for z in t["kodierung"]:
        _, text = ev.verdict_kodierung(z["n"])
        assert f"{ev.tausend(round(z['tabelle']['konf_med']))}" in text and "Konflikte sind keine Zeit" in text
    assert "keine eingefrorene Messung" in ev.verdict_kodierung(5)[1]
    _, text = ev.verdict_eingefroren(10, 50)
    assert "rechnet die App nicht live" in text and "p = 0,5" in text
    assert "keine Messung vor" in ev.verdict_eingefroren(9, 30)[1]
    assert "p = 0,1" in ev.verdict_eingefroren(9, 10)[1]


def test_verdikt_planted_zaehlt_die_zellen_und_nennt_die_dichte_des_ziels():
    t = ev.tabellen()["planted"]
    zellen = [e for e in t if "zufall" in e]
    leichter = sum(1 for e in zellen if e["bild"]["konf_med_alle"] < e["zufall"]["konf_med_alle"])
    for q in range(10, 100, 10):
        kind, text = ev.verdict_planted(q)
        assert kind == "info"
        if q in (10, 30, 50, 70):
            assert f"in {leichter} von {len(zellen)} Zellen" in text and "nicht q" in text
        else:
            assert "keine eingefrorene Messung" in text
    assert "Lösbar ist nicht dasselbe wie in 30 s gefunden" in ev.verdict_planted_negativ()[1]


def test_zelle_findet_float_und_int_schluessel():
    liste = [{"n": 6, "p": 0.3, "x": 1}, {"n": 7, "p": 0.3, "x": 2}]
    assert ev.zelle(liste, n=6, p=0.3)["x"] == 1 and ev.zelle(liste, n=8, p=0.3) is None


@pytest.mark.parametrize("n,p", [(3, 5), (3, 95), (4, 50), (5, 5), (5, 95)])
def test_exakter_anteil_liegt_zwischen_null_und_eins(n, p):
    assert 0.0 <= ev.anteil_exakt(n, p / 100) <= 1.0
