"""Die Regel B3/S23 auf dem n×n-Torus (Rand umlaufend, Moore-Nachbarschaft, synchron) und Zufallszustände.

Eine Einheit je Regel (DEMO-PLAYBOOK §1b): `schritt` ist der Vorwärtsschritt F, `zufallszustand` zieht einen Bernoulli(p)-Zustand,
`dichte` misst die Dichte, `text_bild` zeichnet einen Zustand als Text. Zustände sind int8-Felder mit Einträgen 0 (tot) und 1 (lebendig).
Torus: ab n = 3 hat jede Zelle acht verschiedene Nachbarn (auf dem 3×3-Torus sind es genau die anderen acht Zellen), bei n = 2 nur drei."""

import numpy as np

N_MIN_TORUS = 3


def pruefe_zustand(x) -> np.ndarray:
    """Quadratisches 0/1-Feld mit Seitenlänge n >= 3, sonst ValueError (n = 2 hat nur drei verschiedene Nachbarn je Zelle)."""
    a = np.asarray(x)
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        raise ValueError(f"erwartet ein quadratisches Feld, bekommen {a.shape}")
    if a.shape[0] < N_MIN_TORUS:
        raise ValueError(f"Torus mit n = {a.shape[0]} < {N_MIN_TORUS}: Nachbarn überlappen")
    if not np.isin(a, (0, 1)).all():
        raise ValueError("Einträge müssen 0 oder 1 sein")
    return a.astype(np.int8)


def schritt(x) -> np.ndarray:
    """Vorwärtsschritt F: tot mit genau 3 lebenden Nachbarn wird lebendig, lebendig mit 2 oder 3 bleibt lebendig, sonst tot."""
    x = pruefe_zustand(x)
    s = np.zeros(x.shape, dtype=np.int16)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            if a or b:
                s += np.roll(np.roll(x, a, axis=0), b, axis=1)
    return ((s == 3) | ((x == 1) & (s == 2))).astype(np.int8)


def zufallszustand(rng, n: int, p: float) -> np.ndarray:
    """n×n, jede Zelle unabhängig lebendig mit Wahrscheinlichkeit p, Zeile für Zeile aus `rng.random()` gezogen."""
    if not 0.0 <= p <= 1.0:
        raise ValueError(f"p = {p} liegt außerhalb von 0 bis 1")
    return np.array([[1 if rng.random() < p else 0 for _ in range(n)] for _ in range(n)], dtype=np.int8)


def dichte(x) -> float:
    """Anteil der lebenden Zellen."""
    return float(np.asarray(x).mean())


def text_bild(x, lebend: str = "█", tot: str = "·") -> str:
    """Zustand als Zeilen aus Zeichen: lebende Zellen als Block, tote als Punkt (lesbar auch ohne Farbe)."""
    return "\n".join("".join(lebend if v else tot for v in zeile) for zeile in np.asarray(x))
