"""REQ-12: Wartung nach 500 000 Zyklen, und Dauerlauf (Lebensdauertest in Simulation).

Zwei Ebenen:
- schnell: dieselbe Regel mit einem kleinen Wartungsintervall (läuft bei jedem Testlauf);
- Dauertest: echte 500 000 Zyklen, ohne Abkürzung über den Zähler (Marker «dauertest»).

Grenzen der Simulation: Verschleiss, Temperaturwechsel und Mechanik prüft nur ein echter
Prüfstand. Hier wird geprüft, ob die Steuerungslogik über sehr viele Zyklen stabil bleibt.
"""
import pytest

from hilfen import HALTEN, OEFFNEN, SCHLIESSEN, hindernis
from tuersteuerung import Konfiguration, Tuersteuerung, Zustand

ZYKLUS_S = OEFFNEN + HALTEN + SCHLIESSEN


def normaler_zyklus(tuer):
    tuer.bewegung()
    tuer.tick(ZYKLUS_S)


def zyklus_mit_hindernis(tuer):
    tuer.bewegung()
    tuer.tick(OEFFNEN + HALTEN + 0.5)  # Tür schliesst bereits
    hindernis(tuer)
    tuer.tick(OEFFNEN + HALTEN + SCHLIESSEN)


# ---------- schnell: Grenze mit kleinem Intervall ----------
@pytest.mark.req("REQ-12")
def test_wartung_genau_beim_intervall_faellig_schnell():
    tuer = Tuersteuerung(Konfiguration(wartungsintervall_zyklen=10))
    for _ in range(9):
        normaler_zyklus(tuer)
    assert tuer.zyklen == 9
    assert not tuer.wartung_faellig
    normaler_zyklus(tuer)
    assert tuer.zyklen == 10
    assert tuer.wartung_faellig


# ---------- Dauertests: 500 000 echte Zyklen ----------
@pytest.mark.req("REQ-12")
@pytest.mark.dauertest
def test_wartung_faellig_genau_nach_500000_zyklen(tuer):
    for _ in range(499_999):
        normaler_zyklus(tuer)
    assert tuer.zyklen == 499_999
    assert not tuer.wartung_faellig, "Wartung zu früh gemeldet"
    normaler_zyklus(tuer)
    assert tuer.zyklen == 500_000
    assert tuer.wartung_faellig
    assert tuer.zustand is Zustand.GESCHLOSSEN


@pytest.mark.req("REQ-07")
@pytest.mark.req("REQ-12")
@pytest.mark.dauertest
@pytest.mark.xfail(strict=True, reason="DEF-02: vereinzelte Hindernisse summieren sich über Zyklen zur Störung")
def test_dauerlauf_mit_vereinzelten_hindernissen_bleibt_ohne_stoerung(tuer):
    """Realistischer Betrieb: alle 1000 Zyklen geht jemand in die schliessende Tür."""
    for nummer in range(1, 500_001):
        if nummer % 1000 == 0:
            zyklus_mit_hindernis(tuer)
        else:
            normaler_zyklus(tuer)
        assert tuer.zustand is Zustand.GESCHLOSSEN, f"Störung «{tuer.stoerungsgrund}» in Zyklus {nummer}"
    assert tuer.zyklen == 500_000
