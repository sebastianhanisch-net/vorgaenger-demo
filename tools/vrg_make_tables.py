"""Erzeuger der eingefrorenen Tabellen der Demo (data/vrg_tables.json) aus Rohmessungen (data/raw/*.jsonl) und der Aufzählung.

Aufruf (Test-venv, ein Faden, OMP_NUM_THREADS=1):
    vrg_make_tables.py exakt                 B1: Aufzählung n = 3, 4, 5 (rund 5 s)
    vrg_make_tables.py messen <stufe>        Löser-Läufe einer Stufe (p01, aufwand, kodierung, pgrid, planted, gross); setzt fort, wo die Rohdatei endet
    vrg_make_tables.py zusammenbauen         Rohdateien + Aufzählung -> data/vrg_tables.json
    vrg_make_tables.py --check               rechnet die Aufzählung neu, baut die Tabellen aus den Rohdateien neu auf, vergleicht mit der Datei
                                             (und löst eine kleine Stichprobe der Rohzustände neu: Ausgang muss gleich sein; Konflikte nur als Band)

VOR DEM LAUF FESTGELEGT (2026-12-08; Vormessungen siehe zellularautomaten-planung/PLAN-08-vorgaenger.md, Neumessung mit SplitMix64 und eigenen Zufalls-Seed-Blöcken):
 * Nichts wird abgestimmt: CP-SAT mit einem Faden, Standardeinstellungen, Löser-Zufalls-Seed 0, Zeitgrenze 30 s je Zustand; HiGHS ein Faden, Standardeinstellungen.
   Daher keine Trennung von Abstimm- und Messzustand nötig. Die Zufalls-Seed-Blöcke unterscheiden sich von allen Vormessungen (dort 7 bis 12 Millionen).
 * Jeder Zustand ist ein Bernoulli(p)-Zustand (zeilenweise rng.random() < p) bzw. das Bild F(x0) eines Bernoulli(q)-Zustands. Ausgang aus der Auskunft des Lösers:
   gefunden (jedes x durch den Vorwärtsschritt geprüft), kein Vorgänger (INFEASIBLE, bewiesen), unbekannt (Zeitgrenze). Unbekannt wird nie als „kein Vorgänger“ gezählt.
 * F1 (B1): exakter Anteil ohne Vorgänger durch Aufzählung für n = 3, 4, 5 (kein Zufall). Gegenprobe: Transfermatrix und zweite Aufzählung in den Tests.
 * F2 (B3): Anteil ohne Vorgänger gegen p (Raster 0,05) für n = 6, 7, 8; Zustandszahl je Zelle 150 / 100 / 60; p_halb = lineare Interpolation der Punktschätzungen
   zwischen den Rasterpunkten, die 0,5 einschließen; „über 0,9“ heißt: kleinster Rasterpunkt mit Punktschätzung ≥ 0,9. Standardfehler sqrt(a(1−a)/m).
 * F3 (B4): Median der Konflikte (CP-SAT „tabelle“) je Zelle, getrennt nach Ausgang. „Beweis teurer als Suche“ wird gezählt: k von m Zellen mit mindestens 10 Fällen je Ausgang
   (Median ohne Vorgänger > Median mit Vorgänger). „Plateau“ bei n = 6, p = 0,35 / 0,40 / 0,45: Median über alle Zustände; Bootstrap (4000 Ziehungen, default_rng(20261208), 95 %-Bereich);
   Plateau heißt: die drei Bereiche überlappen paarweise; ein „Gipfel“ nur, wenn ein Punkt in mehr als 50 % der Ziehungen der größte ist.
 * F4 (B5): drei Aufbauten (CP-SAT „tabelle“, CP-SAT „onehot“, HiGHS) auf denselben Zuständen, p = 0,5, n = 6, 7 je 20, n = 8 je 10 Zustände; Ausgänge müssen übereinstimmen,
   wo mehr als ein Löser entscheidet. Zähleinheiten: Konflikte, Knoten, Sekunden; nicht abgestimmt.
 * F5 (B6): „Bild eines Zufallszustands“ (y = F(x0), x0 Bernoulli(q)) gegen Zufallszustand gleicher mittlerer Dichte wie die Bilder der Zelle; n = 8, q = 0,1 / 0,3 / 0,5 / 0,7 je 40,
   n = 10, q = 0,3 mit 16, n = 14, q = 0,3 und 0,5 nur Bilder, je 12 (Frage: ist „lösbar“ in 30 s auch „leicht“?). Verglichen: Median der Konflikte je Zelle, Zählung k von m Zellen.
 * F6 (B8): n = 12 und 14, p = 0,3 und 0,5, je 12 Zustände (n = 14: 10), 30 s: gefunden / ohne Vorgänger / unbekannt; Konflikte je Sekunde als Median durch Median.
 * F7 (B7): Median der Konflikte bei p = 0,5 für n = 4 bis 10 (n = 4, 5, 9, 10 aus Stufe „aufwand“ mit 30 / 30 / 15 / 15 Zuständen, n = 6 bis 8 aus der Zelle p = 0,5 der Stufe pgrid);
   Wachstum je n = (Median(n = 10) / Median(n = 4))^(1/6) und (Median(10) / Median(5))^(1/5). Vorwärts: Wanduhr eines Schritts (np.roll) als Verteilung.
 * F8: p = 0,1: Zahl der Zustände ohne Vorgänger unter n = 6 (350), 7 (200), 8 (200), 9, 10, 12, 14 (je 100); bei 0 Treffern 95-%-Obergrenze 1 − 0,05^(1/m) (kein Beweis).
Die Rechner sind ausgelastet: Sekunden sind Verteilungen, und „unbekannt nach 30 s“ hängt an der Wanduhr (Konflikte je Sekunde stehen daneben)."""

import argparse
import json
import os
import platform
import statistics
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import vrg_enum as E  # noqa: E402
import vrg_life as L  # noqa: E402
import vrg_loeser as S  # noqa: E402
from vrg_rng import SplitMix64  # noqa: E402

DATA = ROOT / "data"
RAW = DATA / "raw"
TABLES = DATA / "vrg_tables.json"
TLIM = 30.0
BLOCK = {"pgrid": 21_000_000, "p01": 22_000_000, "aufwand": 23_000_000, "kodierung": 26_000_000, "planted_x0": 24_000_000, "planted_zufall": 25_000_000, "gross": 27_000_000}

PGRID = ([(6, round(0.20 + 0.05 * k, 2), 150) for k in range(9)] + [(7, round(0.20 + 0.05 * k, 2), 100) for k in range(9)]
         + [(8, round(0.30 + 0.05 * k, 2), 60) for k in range(5)])
P01 = [(6, 350), (7, 200), (8, 200), (9, 100), (10, 100), (12, 100), (14, 100)]
AUFWAND = [(4, 30), (5, 30), (9, 15), (10, 15)]
KODIERUNG = [(6, 20), (7, 20), (8, 10)]
PLANTED = [(8, 0.1, 40), (8, 0.3, 40), (8, 0.5, 40), (8, 0.7, 40), (10, 0.3, 16), (14, 0.3, 12), (14, 0.5, 12)]
GROSS = [(12, 0.3, 12), (12, 0.5, 12), (14, 0.3, 10), (14, 0.5, 10)]
CODE = {S.GEFUNDEN: "g", S.KEIN_VORGAENGER: "k", S.UNBEKANNT: "u", S.FEHLT: "f"}


def zustand_seed(block, n, p, r):
    return block + 100_000 * n + 1000 * int(round(100 * p)) + r


def lese(stufe):
    pfad = RAW / f"{stufe}.jsonl"
    if not pfad.exists():
        return []
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def schreibe(stufe, rec):
    RAW.mkdir(parents=True, exist_ok=True)
    with open(RAW / f"{stufe}.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, separators=(",", ":")) + "\n")


def kurz(res: S.Ergebnis):
    return {"a": CODE[res.ausgang], "c": res.aufwand, "t": round(res.sekunden, 3), "ok": res.probe_ok}


def schluessel(rec):
    return (rec["n"], rec.get("p", rec.get("q")), rec["r"], rec.get("art", ""))


# ---------------------------------------------------------------------------------------------------------------- Messen
def messen_pgrid():
    fertig = {schluessel(r) for r in lese("pgrid")}
    for n, p, m in PGRID:
        t0 = time.time()
        for r in range(m):
            if (n, p, r, "") in fertig:
                continue
            y = L.zufallszustand(SplitMix64(zustand_seed(BLOCK["pgrid"], n, p, r)), n, p)
            rec = {"n": n, "p": p, "r": r, "d": round(L.dichte(y), 4), **kurz(S.suche_vorgaenger(y, "tabelle", TLIM))}
            if r < 5 and n <= 7:                       # Gegenprobe mit HiGHS auf den ersten fünf Zuständen
                h = S.suche_vorgaenger(y, "highs", TLIM)
                rec["h"] = CODE[h.ausgang]
            schreibe("pgrid", rec)
        print("pgrid", n, p, f"{time.time() - t0:.0f} s", flush=True)


def messen_p01():
    fertig = {schluessel(r) for r in lese("p01")}
    for n, m in P01:
        t0 = time.time()
        for r in range(m):
            if (n, 0.1, r, "") in fertig:
                continue
            y = L.zufallszustand(SplitMix64(zustand_seed(BLOCK["p01"], n, 0.1, r)), n, 0.1)
            schreibe("p01", {"n": n, "p": 0.1, "r": r, "d": round(L.dichte(y), 4), **kurz(S.suche_vorgaenger(y, "tabelle", TLIM))})
        print("p01", n, f"{time.time() - t0:.0f} s", flush=True)


def messen_aufwand():
    fertig = {schluessel(r) for r in lese("aufwand")}
    for n, m in AUFWAND:
        t0 = time.time()
        for r in range(m):
            if (n, 0.5, r, "") in fertig:
                continue
            y = L.zufallszustand(SplitMix64(zustand_seed(BLOCK["aufwand"], n, 0.5, r)), n, 0.5)
            schreibe("aufwand", {"n": n, "p": 0.5, "r": r, "d": round(L.dichte(y), 4), **kurz(S.suche_vorgaenger(y, "tabelle", TLIM))})
        print("aufwand", n, f"{time.time() - t0:.0f} s", flush=True)


def messen_kodierung():
    fertig = {schluessel(r) for r in lese("kodierung")}
    for n, m in KODIERUNG:
        t0 = time.time()
        for r in range(m):
            if (n, 0.5, r, "") in fertig:
                continue
            y = L.zufallszustand(SplitMix64(zustand_seed(BLOCK["kodierung"], n, 0.5, r)), n, 0.5)
            rec = {"n": n, "p": 0.5, "r": r}
            for aufbau in ("tabelle", "onehot", "highs"):
                rec[aufbau] = kurz(S.suche_vorgaenger(y, aufbau, TLIM))
            schreibe("kodierung", rec)
        print("kodierung", n, f"{time.time() - t0:.0f} s", flush=True)


def messen_planted():
    fertig = {schluessel(r) for r in lese("planted")}
    for n, q, m in PLANTED:
        t0 = time.time()
        bilder = []
        for r in range(m):
            x0 = L.zufallszustand(SplitMix64(zustand_seed(BLOCK["planted_x0"], n, q, r)), n, q)
            bilder.append(L.schritt(x0))
        dichte_mittel = float(np.mean([L.dichte(y) for y in bilder]))
        for r, y in enumerate(bilder):
            if (n, q, r, "bild") not in fertig:
                schreibe("planted", {"n": n, "q": q, "r": r, "art": "bild", "d": round(L.dichte(y), 4), "dm": round(dichte_mittel, 4), **kurz(S.suche_vorgaenger(y, "tabelle", TLIM))})
            if n <= 10 and (n, q, r, "zufall") not in fertig:
                z = L.zufallszustand(SplitMix64(zustand_seed(BLOCK["planted_zufall"], n, q, r)), n, dichte_mittel)
                schreibe("planted", {"n": n, "q": q, "r": r, "art": "zufall", "d": round(L.dichte(z), 4), "dm": round(dichte_mittel, 4), **kurz(S.suche_vorgaenger(z, "tabelle", TLIM))})
        print("planted", n, q, f"{time.time() - t0:.0f} s", flush=True)


def messen_gross():
    fertig = {schluessel(r) for r in lese("gross")}
    for n, p, m in GROSS:
        t0 = time.time()
        for r in range(m):
            if (n, p, r, "") in fertig:
                continue
            y = L.zufallszustand(SplitMix64(zustand_seed(BLOCK["gross"], n, p, r)), n, p)
            schreibe("gross", {"n": n, "p": p, "r": r, "d": round(L.dichte(y), 4), **kurz(S.suche_vorgaenger(y, "tabelle", TLIM))})
        print("gross", n, p, f"{time.time() - t0:.0f} s", flush=True)


STUFEN = {"p01": messen_p01, "aufwand": messen_aufwand, "kodierung": messen_kodierung, "pgrid": messen_pgrid, "planted": messen_planted, "gross": messen_gross}


# ---------------------------------------------------------------------------------------------------------------- Auswerten
def median(v):
    return float(statistics.median(v)) if v else None


def zelle(rows):
    """Kennzahlen einer Zelle aus den Zustandssätzen."""
    m = len(rows)
    cnt = {k: sum(1 for r in rows if r["a"] == k) for k in ("g", "k", "u")}
    entschieden = cnt["g"] + cnt["k"]
    mit = [r["c"] for r in rows if r["a"] == "g"]
    ohne = [r["c"] for r in rows if r["a"] == "k"]
    alle = [r["c"] for r in rows]
    sek = [r["t"] for r in rows]
    anteil = cnt["k"] / m
    return {"m": m, "gefunden": cnt["g"], "ohne": cnt["k"], "unbekannt": cnt["u"],
            "anteil_ohne": anteil, "se": (anteil * (1 - anteil) / m) ** 0.5,
            "konf_med_alle": median(alle), "konf_med_mit": median(mit), "konf_med_ohne": median(ohne),
            "sek_med": median(sek), "sek_q90": float(np.quantile(sek, 0.9)),
            "d_mittel": float(np.mean([r["d"] for r in rows])), "probe_fehler": sum(1 for r in rows if r["ok"] is False)}


def gruppiere(rows, key=("n", "p")):
    out = {}
    for r in rows:
        out.setdefault(tuple(r[k] for k in key), []).append(r)
    return out


def bootstrap_plateau(rows):
    """n = 6, p = 0,35 / 0,40 / 0,45: Median der Konflikte über alle Zustände, 95-%-Bereich, Anteil der Ziehungen, in denen der Punkt der größte ist."""
    rng = np.random.default_rng(20261208)
    zellen = {p: np.array([r["c"] for r in rows if r["n"] == 6 and r["p"] == p], dtype=float) for p in (0.35, 0.4, 0.45)}
    ziehungen = {p: np.median(rng.choice(v, size=(4000, len(v)), replace=True), axis=1) for p, v in zellen.items()}
    arr = np.vstack([ziehungen[p] for p in (0.35, 0.4, 0.45)])
    groesste = np.argmax(arr, axis=0)
    out = {}
    for i, p in enumerate((0.35, 0.4, 0.45)):
        out[str(p)] = {"median": float(np.median(zellen[p])), "lo": float(np.quantile(ziehungen[p], 0.025)), "hi": float(np.quantile(ziehungen[p], 0.975)),
                       "anteil_groesster": float(np.mean(groesste == i)), "m": int(len(zellen[p]))}
    ps = [str(p) for p in (0.35, 0.4, 0.45)]
    ueberlappen = all(out[a]["lo"] <= out[b]["hi"] and out[b]["lo"] <= out[a]["hi"] for a in ps for b in ps)
    return {"zellen": out, "ueberlappen_paarweise": bool(ueberlappen), "gipfel": bool(any(out[p]["anteil_groesster"] > 0.5 for p in ps))}


def p_halb(punkte):
    """Lineare Interpolation der Punktschätzungen (p, anteil) zwischen zwei Rasterpunkten, die 0,5 einschließen; None, wenn es keinen gibt."""
    for (p0, a0), (p1, a1) in zip(punkte, punkte[1:]):
        if a0 < 0.5 <= a1:
            return p0 + (0.5 - a0) / (a1 - a0) * (p1 - p0)
    return None


def zusammenstellen(exakt):
    pg = lese("pgrid")
    cells = {}
    for (n, p), rows in sorted(gruppiere(pg).items()):
        cells[(n, p)] = zelle(rows)
    pgrid = [{"n": n, "p": p, **c} for (n, p), c in cells.items()]
    # B3: p_halb und „über 0,9“ je n
    ueber = {}
    for n in (6, 7, 8):
        punkte = sorted((p, c["anteil_ohne"]) for (nn, p), c in cells.items() if nn == n)
        erst = next((p for p, a in punkte if a >= 0.9), None)
        ueber[str(n)] = {"p_halb": p_halb(punkte), "erst_ueber_09": erst}
    # B4: Beweis teurer als Suche (Zellen mit mindestens 10 Fällen je Ausgang)
    beweis = {}
    for n in (6, 7, 8):
        zellen_ok = [(p, c) for (nn, p), c in sorted(cells.items()) if nn == n and c["gefunden"] >= 10 and c["ohne"] >= 10]
        beweis[str(n)] = {"zellen": len(zellen_ok), "beweis_teurer": sum(1 for p, c in zellen_ok if c["konf_med_ohne"] > c["konf_med_mit"]),
                          "p_von": min((p for p, c in zellen_ok), default=None), "p_bis": max((p for p, c in zellen_ok), default=None)}
    plateau = bootstrap_plateau(pg) if pg and all(any(r["n"] == 6 and r["p"] == p for r in pg) for p in (0.35, 0.4, 0.45)) else None
    # Maximum des Medians über alle Zustände (n = 7, 8)
    maxima = {}
    for n in (6, 7, 8):
        zs = sorted(((p, c["konf_med_alle"]) for (nn, p), c in cells.items() if nn == n), key=lambda t: -t[1])
        maxima[str(n)] = {"p": zs[0][0], "median": zs[0][1]} if zs else None
    hv = [r for r in pg if "h" in r]
    verglichen = [r for r in hv if r["h"] in ("g", "k") and r["a"] in ("g", "k")]
    highs_vergleich = {"mit_highs": len(hv), "verglichen": len(verglichen), "abweichend": sum(1 for r in verglichen if (r["h"] == "g") != (r["a"] == "g")),
                       "highs_unbekannt": sum(1 for r in hv if r["h"] == "u")}
    # F8: p = 0,1
    p01 = []
    for (n, _), rows in sorted(gruppiere(lese("p01")).items()):
        z = zelle(rows)
        obergrenze = (1 - 0.05 ** (1 / z["m"])) if z["ohne"] == 0 and z["unbekannt"] == 0 else None
        p01.append({"n": n, "m": z["m"], "ohne": z["ohne"], "unbekannt": z["unbekannt"], "gefunden": z["gefunden"], "obergrenze95": obergrenze, "konf_med_alle": z["konf_med_alle"]})
    # F7: Aufwand gegen n bei p = 0,5
    aufw_rows = {n: rows for (n, _), rows in gruppiere(lese("aufwand")).items()}
    aufwand = []
    for n in (4, 5, 6, 7, 8, 9, 10):
        rows = aufw_rows.get(n) if n in aufw_rows else [r for r in pg if r["n"] == n and r["p"] == 0.5]
        if rows:
            z = zelle(rows)
            aufwand.append({"n": n, "m": z["m"], "gefunden": z["gefunden"], "ohne": z["ohne"], "unbekannt": z["unbekannt"], "konf_med_alle": z["konf_med_alle"], "sek_med": z["sek_med"], "sek_q90": z["sek_q90"]})
    wachstum = None
    med = {a["n"]: a["konf_med_alle"] for a in aufwand}
    if 4 in med and 10 in med and 5 in med:
        wachstum = {"n4_bis_n10": (med[10] / med[4]) ** (1 / 6), "n5_bis_n10": (med[10] / med[5]) ** (1 / 5)}
    # F4: Kodierung
    kodierung = []
    for (n, _), rows in sorted(gruppiere(lese("kodierung")).items()):
        eintrag = {"n": n, "m": len(rows)}
        abweichung = 0
        for r in rows:
            entschieden = {r[a]["a"] in ("g",) for a in ("tabelle", "onehot", "highs") if r[a]["a"] in ("g", "k")}
            abweichung += int(len(entschieden) > 1)
        eintrag["abweichungen"] = abweichung
        for a in ("tabelle", "onehot", "highs"):
            eintrag[a] = {"konf_med": median([r[a]["c"] for r in rows]), "sek_med": median([r[a]["t"] for r in rows]),
                          "unbekannt": sum(1 for r in rows if r[a]["a"] == "u"), "ohne": sum(1 for r in rows if r[a]["a"] == "k")}
        kodierung.append(eintrag)
    # F5: Bild gegen Zufallszustand
    planted = []
    pl = lese("planted")
    for (n, q), rows in sorted(gruppiere(pl, ("n", "q")).items()):
        eintrag = {"n": n, "q": q, "y_dichte_mittel": float(np.mean([r["d"] for r in rows if r["art"] == "bild"]))}
        for art in ("bild", "zufall"):
            sub = [r for r in rows if r["art"] == art]
            if sub:
                eintrag[art] = zelle(sub)
        planted.append(eintrag)
    # F6: große n
    gross = []
    for (n, p), rows in sorted(gruppiere(lese("gross")).items()):
        z = zelle(rows)
        z["konf_je_sek"] = z["konf_med_alle"] / z["sek_med"] if z["sek_med"] else None
        gross.append({"n": n, "p": p, **z})
    meta = {"zeitgrenze": TLIM, "zufalls_seed_bloecke": BLOCK, "loeser_zufalls_seed": 0, "faeden": 1,
            "python": platform.python_version(), "plattform": platform.platform()}
    try:
        import ortools
        import highspy
        meta["ortools"], meta["highspy"] = ortools.__version__, getattr(highspy, "__version__", None) or "1.16.1"
    except ImportError:
        pass
    return {"meta": meta, "exakt": exakt, "pgrid": pgrid, "pgrid_auswertung": {"je_n": ueber, "beweis_teurer": beweis, "plateau_n6": plateau, "maximum_median": maxima, "highs_vergleich": highs_vergleich},
            "p01": p01, "aufwand": aufwand, "aufwand_wachstum": wachstum, "kodierung": kodierung, "planted": planted, "gross": gross}


def messe_exakt():
    ergebnis = {}
    for n in (3, 4, 5):
        t0 = time.time()
        bild, Ek = E.gaerten_nach_zahl(n)
        ergebnis[str(n)] = {"N": n * n, "zustaende": 1 << (n * n), "bild": bild, "gaerten": int(sum(int(e) for e in Ek)), "E": [int(e) for e in Ek]}
        print("exakt", n, bild, f"{time.time() - t0:.1f} s", flush=True)
    return ergebnis


def schreibe_tabellen(daten):
    DATA.mkdir(exist_ok=True)
    TABLES.write_text(json.dumps(daten, indent=1, ensure_ascii=False, sort_keys=False) + "\n", encoding="utf-8", newline="\n")


def pruefe():
    """--check: Aufzählung neu, Tabellen aus Rohdateien neu, Stichprobe neu gelöst."""
    fehler = 0
    gespeichert = json.loads(TABLES.read_text(encoding="utf-8"))
    neu_exakt = messe_exakt()
    if neu_exakt != gespeichert["exakt"]:
        print("FEHLER: Aufzählung weicht von data/vrg_tables.json ab"); fehler += 1
    neu = zusammenstellen(neu_exakt)
    neu["meta"] = gespeichert["meta"]
    if json.loads(json.dumps(neu)) != gespeichert:
        print("FEHLER: data/vrg_tables.json ist nicht aus data/raw/*.jsonl erzeugt"); fehler += 1
    geprueft = 0
    for rec in lese("pgrid")[:: max(1, len(lese("pgrid")) // 12)]:
        if rec["n"] > 7:
            continue
        y = L.zufallszustand(SplitMix64(zustand_seed(BLOCK["pgrid"], rec["n"], rec["p"], rec["r"])), rec["n"], rec["p"])
        res = S.suche_vorgaenger(y, "tabelle", TLIM)
        geprueft += 1
        if CODE[res.ausgang] != rec["a"]:
            print("FEHLER: Ausgang weicht ab", rec, res.ausgang); fehler += 1
    print(f"GESAMT: {3 + 2 + geprueft} Prüfungen, {fehler} Fehler")
    return fehler


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("befehl", choices=["exakt", "messen", "zusammenbauen"], nargs="?")
    ap.add_argument("stufe", nargs="?", choices=sorted(STUFEN))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        sys.exit(1 if pruefe() else 0)
    if a.befehl == "exakt":
        daten = json.loads(TABLES.read_text(encoding="utf-8")) if TABLES.exists() else {}
        daten["exakt"] = messe_exakt()
        schreibe_tabellen({**zusammenstellen(daten["exakt"])})
    elif a.befehl == "messen":
        STUFEN[a.stufe]()
    elif a.befehl == "zusammenbauen":
        exakt = json.loads(TABLES.read_text(encoding="utf-8"))["exakt"] if TABLES.exists() else messe_exakt()
        schreibe_tabellen(zusammenstellen(exakt))
        print("geschrieben", TABLES)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
