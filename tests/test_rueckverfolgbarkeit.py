"""Prüft das Testprojekt selbst: Jede Anforderung hat mindestens einen Test,
und jeder Test verweist nur auf Anforderungen, die es in SPEZIFIKATION.md gibt."""
import re
from pathlib import Path

import pytest

from conftest import anforderungen_aus_spezifikation

TESTS = Path(__file__).resolve().parent


def ids_in_den_tests() -> set[str]:
    ids = set()
    for datei in TESTS.glob("test_*.py"):
        ids |= set(re.findall(r'mark\.req\("(REQ-\d{2})"\)', datei.read_text(encoding="utf-8")))
    return ids


@pytest.mark.meta
def test_jede_anforderung_hat_mindestens_einen_test():
    fehlend = set(anforderungen_aus_spezifikation()) - ids_in_den_tests()
    assert not fehlend, f"Anforderungen ohne Test: {sorted(fehlend)}"


@pytest.mark.meta
def test_tests_verweisen_nur_auf_bestehende_anforderungen():
    unbekannt = ids_in_den_tests() - set(anforderungen_aus_spezifikation())
    assert not unbekannt, f"Unbekannte Anforderungen in Tests: {sorted(unbekannt)}"
