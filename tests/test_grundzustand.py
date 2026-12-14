"""REQ-01: Grundzustand nach dem Einschalten."""
import pytest

from tuersteuerung import Betriebsart, Zustand


@pytest.mark.req("REQ-01")
def test_tuer_ist_nach_dem_einschalten_geschlossen(tuer):
    assert tuer.zustand is Zustand.GESCHLOSSEN
    assert tuer.oeffnungsgrad == 0


@pytest.mark.req("REQ-01")
def test_betriebsart_ist_automatik_und_zaehler_auf_null(tuer):
    assert tuer.betriebsart is Betriebsart.AUTOMATIK
    assert tuer.zyklen == 0
    assert not tuer.wartung_faellig
