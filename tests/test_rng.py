"""SplitMix64: bekannter Prüfwert und Kopier-Test gegen die Vorlage im Website-Repo (Zufall ohne C-Bibliothek, auf jeder Plattform bitgleich)."""

from pathlib import Path

import pytest

from vrg_rng import SplitMix64

VORLAGE = Path(__file__).resolve().parents[2] / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"


def test_splitmix64_erste_ausgabe_zufalls_seed_0():
    """Prüfwert (Handbeispiel E): Zufalls-Seed 0 gibt als erste Ausgabe 0xE220A8397B1DCDAF."""
    assert SplitMix64(0).next_u64() == 0xE220A8397B1DCDAF


def test_zufallszahlen_liegen_in_0_bis_1_und_sind_reproduzierbar():
    a, b = SplitMix64(12345), SplitMix64(12345)
    folge = [a.random() for _ in range(1000)]
    assert folge == [b.random() for _ in range(1000)]
    assert all(0.0 <= v < 1.0 for v in folge)
    assert 0.45 < sum(folge) / 1000 < 0.55


def test_kopie_stimmt_mit_der_vorlage_ueberein_falls_vorhanden():
    if not VORLAGE.exists():
        pytest.skip("Vorlage im Website-Repo nicht vorhanden (z. B. in der CI)")
    kopie = (Path(__file__).resolve().parent.parent / "vrg_rng.py").read_text(encoding="utf-8").replace("\r\n", "\n")
    assert kopie == VORLAGE.read_text(encoding="utf-8").replace("\r\n", "\n")
