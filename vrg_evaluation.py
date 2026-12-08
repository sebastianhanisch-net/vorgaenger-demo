"""Kennzahlen und Verdikte. Jedes Verdikt ist eine reine Funktion (Art, Text); jede Zahl im Text kommt aus der Rechnung oder aus data/vrg_tables.json
(eingefrorene Messung, Erzeuger tools/vrg_make_tables.py), nie hartcodiert (DEMO-PLAYBOOK §1d)."""

import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

import vrg_constants as C
import vrg_enum as E
import vrg_life as L
import vrg_loeser as S
from vrg_rng import SplitMix64

TABELLEN_PFAD = Path(__file__).resolve().parent / "data" / "vrg_tables.json"
BLOCK_APP_ZIEL, BLOCK_APP_START = 0, 5_000_000      # Zufalls-Seed-Versatz: Zielzustand y gegen Startzustand x0 (Experiment „Start- gegen Zieldichte“)


@lru_cache(maxsize=1)
def tabellen() -> dict:
    return json.loads(TABELLEN_PFAD.read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------------------------------------------ Formatierung
def de(x: float, stellen: int = 1) -> str:
    """Zahl mit Dezimalkomma."""
    return f"{x:.{stellen}f}".replace(".", ",")


def prozent(a: float, stellen: int = 1) -> str:
    return f"{de(100 * a, stellen)} %"


def tausend(n: int) -> str:
    return f"{int(n):,}".replace(",", " ")


def stellen_fuer(a: float) -> int:
    """Eine Stelle, bei sehr kleinen Anteilen (unter 1 %) zwei."""
    return 2 if 0 < a < 0.01 else 1


# ------------------------------------------------------------------------------------------------------------------ Zustände
def ziel_zustand(n: int, p_prozent: int, seed: int) -> np.ndarray:
    """Zielzustand y: Bernoulli(p)-Zustand aus dem Zufalls-Seed (SplitMix64)."""
    return L.zufallszustand(SplitMix64(seed + BLOCK_APP_ZIEL), n, p_prozent / 100.0)


def bild_zustand(n: int, q_prozent: int, seed: int):
    """(x0, y): x0 ein Bernoulli(q)-Zustand, y = F(x0) hat also sicher einen Vorgänger."""
    x0 = L.zufallszustand(SplitMix64(seed + BLOCK_APP_START), n, q_prozent / 100.0)
    return x0, L.schritt(x0)


def anteil_exakt(n: int, p: float) -> float:
    """Exakter Anteil der Zustände ohne Vorgänger unter Bernoulli(p) auf dem n×n-Torus, n = 3, 4, 5 (aus der Aufzählung)."""
    z = tabellen()["exakt"][str(n)]
    return E.anteil_ohne_vorgaenger(z["E"], z["N"], p)


def zelle(tab_liste: list, **bedingung):
    """Eintrag einer Tabellenliste mit den gegebenen Schlüsselwerten (z. B. n = 6, p = 0.5) oder None."""
    for z in tab_liste:
        if all(math.isclose(z.get(k, math.nan), v) if isinstance(v, float) else z.get(k) == v for k, v in bedingung.items()):
            return z
    return None


# ------------------------------------------------------------------------------------------------------------------ Verdikt: Suche
def verdict_suche(res: S.Ergebnis, n: int, p_prozent: int, aufbau: str, zeit: float, grenze: int) -> tuple[str, str]:
    """Verdikt zum Ergebnis eines Löser-Laufs. Die drei Ausgänge werden nie vermischt: „unbekannt“ ist keine Aussage über die Existenz."""
    name = C.AUFBAU_LABELS[aufbau]
    aufwand = f"{tausend(res.aufwand)} {res.einheit}" if res.aufwand is not None else "–"
    if res.ausgang == S.FEHLT:
        return "error", f"Der Löser steht in dieser Umgebung nicht zur Verfügung ({res.status_roh}); die Suche entfällt. Die eingefrorenen Messungen unten sind davon unberührt."
    if res.ausgang == S.GEFUNDEN:
        if res.probe_ok is not True:
            return "error", "Prüfer verletzt: der gelieferte Zustand x erzeugt mit dem Vorwärtsschritt **nicht** den Zielzustand y. Das Ergebnis wird nicht als Vorgänger gezeigt."
        return "success", (f"**Vorgänger gefunden** ({name}, {aufwand}, {de(res.sekunden, 2)} s) und durch den Vorwärtsschritt bestätigt: F(x) = y gilt für alle {n * n} Zellen. "
                           "Die Suche liefert **einen** Vorgänger, nicht alle.")
    if res.ausgang == S.KEIN_VORGAENGER:
        return "info", (f"**Kein Vorgänger** ({name}, {aufwand}, {de(res.sekunden, 2)} s): der Löser hat bewiesen, dass es keinen Zustand x mit F(x) = y gibt. "
                        f"Dieser Zielzustand (n = {n}, p = {de(p_prozent / 100, 2)}) ist ein **Garten Eden** (englisch Orphan); gesagt ist das nur für diesen einen Zustand.")
    grenzen = f"Zeitgrenze {de(zeit, 0)} s" + (f" oder {tausend(grenze)} {res.einheit.lower()}" if grenze else "")
    return "warning", (f"**Unbekannt** nach {de(res.sekunden, 1)} s ({name}, {aufwand}, {grenzen}): der Löser hat weder einen Vorgänger gefunden noch bewiesen, dass es keinen gibt. "
                       "Das ist **keine** Aussage „kein Vorgänger“; mit mehr Zeit kann jeder der beiden anderen Ausgänge folgen.")


# ------------------------------------------------------------------------------------------------------------------ Verdikt: Wahrheit (exakt)
def richtung(werte: list[float]) -> str:
    """„steigt“ / „sinkt“ / „ist nicht monoton“ über die Reihenfolge der Werte."""
    if all(a < b for a, b in zip(werte, werte[1:])):
        return "steigt mit n"
    if all(a > b for a, b in zip(werte, werte[1:])):
        return "sinkt mit n"
    return "ist nicht monoton in n"


def verdict_exakt(p_prozent: int) -> tuple[str, str]:
    """Anteil ohne Vorgänger bei Bernoulli(p) auf dem 3×3-, 4×4- und 5×5-Torus (exakt aus der Aufzählung), mit der Richtung über n."""
    p = p_prozent / 100.0
    a = [anteil_exakt(n, p) for n in C.N_TABELLE]
    teile = ", ".join(f"{n}×{n} {prozent(x, stellen_fuer(x))}" for n, x in zip(C.N_TABELLE, a))
    return "info", (f"Bei p = {de(p, 2)} haben unter Zufallszuständen {teile} **keinen Vorgänger** (exakt, Aufzählung aller Zustände). "
                    f"Der Anteil {richtung(a)}: er hängt von n ab, ein kleiner Torus ist kein Modell eines großen. "
                    "Auf dem 3×3-Torus sind die acht Nachbarn einer Zelle alle anderen Zellen (vollständiger Graph K9); dort ist jedes Muster mit genau vier lebenden Zellen ein Still Life.")


# ------------------------------------------------------------------------------------------------------------------ Verdikt: Aufwand gegen n
def verdict_aufwand(vorwaerts_us: float | None = None) -> tuple[str, str]:
    t = tabellen()
    med = {z["n"]: z["konf_med_alle"] for z in t["aufwand"]}
    w = t["aufwand_wachstum"]
    ns = sorted(med)
    text = (f"Bei p = 0,5 (Zufallszustände, CP-SAT Tabelle, ein Faden, 30 s Grenze) wächst der Median der Konflikte von n = {ns[0]} ({tausend(med[ns[0]])}) auf n = {ns[-1]} "
            f"({tausend(med[ns[-1]])}): geometrisches Mittel des Faktors je Schritt in n {de(w['n4_bis_n10'], 1)} (n = 4 bis 10). ")
    if vorwaerts_us is not None:
        text += f"Der Vorwärtsschritt auf diesem Rechner (np.roll, n = {ns[-1]}): {de(vorwaerts_us, 0)} µs, ohne Suche. "
    zn = {z["n"]: z for z in t["aufwand"]}
    text += (f"Der Median läuft über alle Zustände, auch bei sich änderndem Anteil ohne Vorgänger (n = {ns[0]}: {zn[ns[0]]['ohne']} von {zn[ns[0]]['m']}, n = {ns[-1]}: {zn[ns[-1]]['ohne']} von {zn[ns[-1]]['m']}); "
             "kein Wachstumsgesetz. Gemessen für Zufallszustände auf kleinen Tori, diese Kodierung und diesen Löser; keine Aussage über NP-Schwere.")
    return "info", text


# ------------------------------------------------------------------------------------------------------------------ Verdikt: Dichte
def verdict_dichte(p_prozent: int) -> tuple[str, str]:
    """Zählungen (k von m) je Torusgröße bei p; bei p = 0,10 die Fälle ohne Effekt mit ihren Ausnahmen."""
    t = tabellen()
    p = p_prozent / 100.0
    teile = []
    for n in (4, 5):
        x = anteil_exakt(n, p)
        teile.append(f"{n}×{n} exakt {prozent(x, stellen_fuer(x))}")
    for n in (6, 7, 8):
        z = zelle(t["pgrid"], n=n, p=round(p, 2))
        if z:
            teile.append(f"{n}×{n} {z['ohne']} von {z['m']} gemessenen Zuständen")
    if p_prozent == 10:
        for z in t["p01"]:
            teile.append(f"{z['n']}×{z['n']} {z['ohne']} von {z['m']}" + (f" (95-%-Obergrenze {prozent(z['obergrenze95'])})" if z["obergrenze95"] else ""))
        x4, x5 = anteil_exakt(4, p), anteil_exakt(5, p)
        satz = (f"Bei p = 0,10 sind Zustände ohne Vorgänger auf dem 4×4-Torus nicht selten ({prozent(x4, stellen_fuer(x4))}, exakt), auf dem 5×5-Torus selten ({prozent(x5, stellen_fuer(x5))}, exakt) "
                "und in den Stichproben größerer Tori nicht aufgetreten. Ohne Vorgänger sind: ")
    else:
        satz = f"Bei p = {de(p, 2)} haben ohne Vorgänger: "
    unbek = sum(z["unbekannt"] for z in t["pgrid"]) + sum(z["unbekannt"] for z in t["p01"])
    return "info", (satz + "; ".join(teile) + f". Zählungen aus Stichproben (30 s Zeitgrenze, {unbek} unbekannt) sind keine Beweise für „keiner“; die Obergrenze gilt für diesen Zustandsraum und diese Stichprobe.")


def p_halb_text() -> str:
    teile = ", ".join(f"n = {n}: {de(v, 2)}" for n, v in p_halb_alle())
    return teile + f"; über n = 4 bis 8 {richtung([v for n, v in p_halb_alle()])}"


def p_halb_exakt(n: int) -> float:
    """Kleinstes p auf dem Raster 0,01, bei dem der exakte Anteil ohne Vorgänger mindestens 1/2 beträgt (n = 3, 4, 5)."""
    return next(i / 100 for i in range(1, 100) if anteil_exakt(n, i / 100) >= 0.5)


def p_halb_alle() -> list[tuple[int, float]]:
    """p_halb für n = 4 bis 8: exakt auf dem Raster 0,01 (n = 4, 5), interpoliert aus den Messzellen (n = 6 bis 8); die beiden Verfahren stehen im Text."""
    t = tabellen()["pgrid_auswertung"]["je_n"]
    return [(4, p_halb_exakt(4)), (5, p_halb_exakt(5))] + [(n, t[str(n)]["p_halb"]) for n in (6, 7, 8) if t[str(n)]["p_halb"] is not None]


def plateau_text() -> str | None:
    """Aufwand bei n = 6 gegen p: Bootstrap-Bereiche des Medians und die Einordnung (Plateau, flacher Gipfel oder getrennte Bereiche) nach dem vor dem Lauf festgelegten Kriterium."""
    pl = tabellen()["pgrid_auswertung"].get("plateau_n6")
    if not pl:
        return None
    zs = pl["zellen"]
    bereiche = ", ".join(f"p = {de(float(k), 2)}: {tausend(round(v['median']))} ({tausend(round(v['lo']))} bis {tausend(round(v['hi']))})" for k, v in zs.items())
    text = f"Median der Konflikte über alle Zustände, 95-%-Bootstrap-Bereich (4000 Ziehungen): {bereiche}. "
    k_max = max(zs, key=lambda k: zs[k]["anteil_groesster"])
    if pl["ueberlappen_paarweise"] and not pl["gipfel"]:
        return text + "Die drei Bereiche überlappen paarweise und kein Punkt ist in mehr als der Hälfte der Ziehungen der größte: ein **Plateau**, kein Gipfel."
    if pl["ueberlappen_paarweise"]:
        return text + (f"Die drei Bereiche überlappen paarweise, doch p = {de(float(k_max), 2)} hat in {prozent(zs[k_max]['anteil_groesster'])} der Ziehungen den größten Median: "
                       "ein **flacher Gipfel**, kein klares Plateau.")
    return text + "Die Bereiche überlappen nicht alle; es gibt keinen Anlass, von einem Plateau zu sprechen."


def gross_zaehlung() -> str:
    """Zählung der Ausgänge „unbekannt“ für n >= 12, getrennt nach p (für die Tabelle der Annahmen)."""
    teile = []
    for p in sorted({z["p"] for z in tabellen()["gross"]}):
        zs = [z for z in tabellen()["gross"] if z["p"] == p]
        teile.append(f"p = {de(p, 1)}: {sum(z['unbekannt'] for z in zs)} von {sum(z['m'] for z in zs)}")
    return "; ".join(teile)


def beweis_teurer_text() -> str:
    b = tabellen()["pgrid_auswertung"]["beweis_teurer"]
    return "; ".join(f"n = {n}: {b[str(n)]['beweis_teurer']} von {b[str(n)]['zellen']}" for n in (6, 7, 8))


# ------------------------------------------------------------------------------------------------------------------ Verdikt: Start- gegen Zieldichte
def verdict_planted(q_prozent: int) -> tuple[str, str]:
    t = tabellen()["planted"]
    z = zelle(t, n=C.N_Q_LIVE, q=round(q_prozent / 100.0, 1))
    zellen = [e for e in t if "bild" in e and "zufall" in e]
    leichter = sum(1 for e in zellen if e["bild"]["konf_med_alle"] < e["zufall"]["konf_med_alle"])
    if z is None:
        return "info", "Für dieses q liegt keine eingefrorene Messung vor."
    b, r = z["bild"], z["zufall"]
    text = (f"Startdichte q = {de(q_prozent / 100, 2)} ergibt Zielzustände der mittleren Dichte {de(z['y_dichte_mittel'], 3)} (nicht q). Bei n = {z['n']}: "
            f"Bild von x₀ {b['gefunden']} von {b['m']} gefunden, Median {tausend(round(b['konf_med_alle']))} Konflikte; "
            f"Zufallszustand ähnlicher Dichte {r['gefunden']} gefunden, {r['ohne']} ohne Vorgänger, {r['unbekannt']} unbekannt von {r['m']}, Median {tausend(round(r['konf_med_alle']))} Konflikte. "
            f"Über alle Zellen mit beiden Arten (n = {', '.join(str(n) for n in sorted({e['n'] for e in zellen}))}): Median beim Bild kleiner in {leichter} von {len(zellen)} Zellen.")
    return "info", text


def verdict_planted_negativ() -> tuple[str, str]:
    """„Lösbar heißt nicht leicht“: n = 14, Bilder von Zufallszuständen, 30 s Grenze (nur Bilder, kein Vergleichszustand)."""
    teile = []
    for e in tabellen()["planted"]:
        if e["n"] == 14:
            b = e["bild"]
            teile.append(f"q = {de(e['q'], 1)}: {b['gefunden']} von {b['m']} gefunden, {b['unbekannt']} unbekannt")
    return "info", "n = 14, Bilder (alle lösbar), 30 s Grenze: " + "; ".join(teile) + ". Lösbar ist nicht dasselbe wie in 30 s gefunden; ein Faden, wenige Zustände, kein Beleg für eine Regel."


# ------------------------------------------------------------------------------------------------------------------ Verdikt: unbekannt
def verdict_gross() -> tuple[str, str]:
    teile = [f"n = {z['n']}, p = {de(z['p'], 1)}: {z['unbekannt']} von {z['m']}" for z in tabellen()["gross"]]
    return "warning", ("Nach 30 s unentschieden (unbekannt): " + "; ".join(teile) + ". Ein Anteil „ohne Vorgänger“ über die entschiedenen Zustände wäre verzerrt und wird nicht gezeigt; "
                       "„unbekannt“ sagt auch etwas über die Wanduhr (Konflikte je Sekunde sinken mit n), nicht nur über die Schwierigkeit.")


# ------------------------------------------------------------------------------------------------------------------ Verdikt: Kodierung
def verdict_kodierung(n: int) -> tuple[str, str]:
    z = zelle(tabellen()["kodierung"], n=n)
    if z is None:
        return "info", "Für dieses n liegt keine eingefrorene Messung vor."
    return "info", (f"Konflikte: Tabelle {tausend(round(z['tabelle']['konf_med']))}, onehot {tausend(round(z['onehot']['konf_med']))} (HiGHS: {tausend(round(z['highs']['konf_med']))} Knoten); "
                    f"Sekunden: Tabelle {de(z['tabelle']['sek_med'], 2)}, onehot {de(z['onehot']['sek_med'], 2)}, HiGHS {de(z['highs']['sek_med'], 2)} "
                    f"(Median über {z['m']} Zustände bei p = 0,5, n = {n}, Standardeinstellungen, ein Faden, nicht abgestimmt). Konflikte sind keine Zeit.")


def verdict_eingefroren(n: int, p_prozent: int) -> tuple[str, str]:
    """Für n = 9, 10 rechnet die App nicht live: die eingefrorene Messung dieser Größe (Zufallszustände, p = 0,5 bzw. 0,1)."""
    t = tabellen()
    teile = []
    z = zelle(t["aufwand"], n=n)
    if z and p_prozent == 50:
        teile.append(f"p = 0,5: {z['gefunden']} gefunden, {z['ohne']} ohne Vorgänger, {z['unbekannt']} unbekannt von {z['m']} Zuständen in 30 s, Median {tausend(round(z['konf_med_alle']))} Konflikte, {de(z['sek_med'], 1)} s")
    z1 = next((e for e in t["p01"] if e["n"] == n), None)
    if z1 and p_prozent == 10:
        teile.append(f"p = 0,1: {z1['ohne']} von {z1['m']} ohne Vorgänger")
    if not teile:
        return "info", f"Für n = {n} rechnet die App nicht live. Eingefroren gemessen ist nur p = 0,5 und p = 0,1; für p = {de(p_prozent / 100, 2)} liegt keine Messung vor."
    return "info", f"Für n = {n} rechnet die App nicht live (Zeitgrenze 10 s je Klick). Eingefrorene Messung ({C.TLIM_TABELLEN:.0f} s je Zustand, ein Faden): " + "; ".join(teile) + "."
