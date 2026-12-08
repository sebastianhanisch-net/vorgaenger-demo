"""Die eingefrorenen Tabellen (data/vrg_tables.json): aus den Rohdateien neu erzeugbar, unabhängig nachgezählt, Aufzählung neu gerechnet (n = 3, 4, und 5 mit der Sitzungs-Fixture)."""

import importlib.util
import json
from pathlib import Path

import pytest

import vrg_enum as E

ROOT = Path(__file__).resolve().parent.parent
TAB = json.loads((ROOT / "data" / "vrg_tables.json").read_text(encoding="utf-8"))


def _roh(stufe):
    pfad = ROOT / "data" / "raw" / f"{stufe}.jsonl"
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def test_tabellen_sind_aus_den_rohdateien_erzeugt():
    spec = importlib.util.spec_from_file_location("vrg_make_tables", ROOT / "tools" / "vrg_make_tables.py")
    mt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mt)
    neu = json.loads(json.dumps(mt.zusammenstellen(TAB["exakt"])))
    neu["meta"] = TAB["meta"]
    assert neu == TAB


def test_messzellen_unabhaengig_nachgezaehlt():
    """Zählung mit einfachen Schleifen statt der Erzeugerfunktionen: Ausgänge je Zelle und Anteil ohne Vorgänger."""
    zellen = {}
    for r in _roh("pgrid"):
        z = zellen.setdefault((r["n"], r["p"]), {"g": 0, "k": 0, "u": 0, "m": 0})
        z[r["a"]] += 1
        z["m"] += 1
    assert len(zellen) == len(TAB["pgrid"])
    for e in TAB["pgrid"]:
        z = zellen[(e["n"], e["p"])]
        assert (e["gefunden"], e["ohne"], e["unbekannt"], e["m"]) == (z["g"], z["k"], z["u"], z["m"])
        assert e["anteil_ohne"] == pytest.approx(z["k"] / z["m"], abs=1e-12)
        assert e["probe_fehler"] == 0


def test_kein_zustand_ist_ein_fehler_der_vorwaertsprobe_und_der_loeser_ist_nie_uneins():
    for stufe in ("pgrid", "p01", "aufwand", "gross", "planted"):
        assert all(r["ok"] is not False for r in _roh(stufe)), stufe
    for r in _roh("kodierung"):
        ent = {r[a]["a"] for a in ("tabelle", "onehot", "highs") if r[a]["a"] in ("g", "k")}
        assert len(ent) <= 1, r
    assert TAB["pgrid_auswertung"]["highs_vergleich"]["abweichend"] == 0
    assert all(k["abweichungen"] == 0 for k in TAB["kodierung"])


def test_aufzaehlung_3_und_4_neu_gerechnet():
    for n in (3, 4):
        bild, Ek = E.gaerten_nach_zahl(n)
        e = TAB["exakt"][str(n)]
        assert (bild, [int(v) for v in Ek], int(Ek.sum())) == (e["bild"], e["E"], e["gaerten"])
        assert e["bild"] + e["gaerten"] == e["zustaende"] == 2 ** (n * n)


def test_aufzaehlung_5_neu_gerechnet(bild5):
    bild, Ek = E.gaerten_nach_zahl(5, bild5)
    e = TAB["exakt"]["5"]
    assert (bild, [int(v) for v in Ek], int(Ek.sum())) == (e["bild"], e["E"], e["gaerten"])
    assert e["gaerten"] == 25_033_436 and e["bild"] + e["gaerten"] == 2 ** 25


def test_stichprobe_der_rohzustaende_neu_gelöst_gleicher_ausgang():
    """Neu-Rechnen als Aufzählung der Ausgänge (mathematisch bestimmt), nicht der Konflikte: die ersten Zustände dreier Zellen mit SplitMix64 neu gezogen und gelöst."""
    import vrg_life as L
    import vrg_loeser as S
    from vrg_rng import SplitMix64

    block = TAB["meta"]["zufalls_seed_bloecke"]["pgrid"]
    roh = {(r["n"], r["p"], r["r"]): r for r in _roh("pgrid")}
    geprueft = 0
    for n, p in ((6, 0.3), (6, 0.5), (7, 0.4)):
        for r in range(8):
            y = L.zufallszustand(SplitMix64(block + 100_000 * n + 1000 * round(100 * p) + r), n, p)
            assert abs(L.dichte(y) - roh[(n, p, r)]["d"]) < 1e-4
            res = S.suche_vorgaenger(y, "tabelle", 30.0)
            assert {"gefunden": "g", "kein_vorgaenger": "k", "unbekannt": "u"}[res.ausgang] == roh[(n, p, r)]["a"]
            geprueft += 1
    assert geprueft == 24
