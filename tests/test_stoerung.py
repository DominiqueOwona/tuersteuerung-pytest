"""REQ-11: Störung, Fluchtweg und Quittieren.

Sicherheitsprinzip (fail-safe): Eine Tür im Fluchtweg muss sich bei einer Störung öffnen
und offen bleiben, bis die Ursache behoben und die Störung quittiert ist.
"""
import pytest

from hilfen import HALTEN, OEFFNEN, SCHLIESSEN, bis_schliessen, hindernis
from tuersteuerung import Betriebsart, Zustand


def stoerung_temperatur(tuer, grad=60):
    tuer.temperatur(grad)
    assert tuer.zustand is Zustand.STOERUNG


def stoerung_hindernis(tuer, lichtschranke_bleibt_belegt=False):
    """Drei Hindernisse im selben Schliessvorgang; das letzte bleibt auf Wunsch stehen."""
    bis_schliessen(tuer, schon_geschlossen_s=0.5)
    for _ in range(2):
        hindernis(tuer)
        tuer.tick(OEFFNEN + HALTEN)
    tuer.lichtschranke(True)
    if not lichtschranke_bleibt_belegt:
        tuer.lichtschranke(False)
    assert tuer.zustand is Zustand.STOERUNG
    assert tuer.stoerungsgrund == "Hindernis"


# ---------- Fluchtweg: die Tür fährt auf ----------
@pytest.mark.req("REQ-11")
def test_bei_stoerung_faehrt_die_geschlossene_tuer_ganz_auf(tuer):
    stoerung_temperatur(tuer)
    tuer.tick(1.0)
    assert tuer.oeffnungsgrad == 50
    tuer.tick(1.0)
    assert tuer.oeffnungsgrad == 100
    assert tuer.zustand is Zustand.STOERUNG


@pytest.mark.req("REQ-11")
def test_bei_stoerung_waehrend_des_schliessens_faehrt_die_tuer_wieder_auf(tuer):
    stoerung_hindernis(tuer)
    tuer.tick(OEFFNEN)
    assert tuer.oeffnungsgrad == 100


@pytest.mark.req("REQ-11")
def test_die_tuer_bleibt_in_der_stoerung_offen(tuer):
    stoerung_temperatur(tuer)
    tuer.tick(1000)
    assert tuer.zustand is Zustand.STOERUNG
    assert tuer.oeffnungsgrad == 100


# ---------- Keine Reaktion auf Eingaben ----------
@pytest.mark.req("REQ-11")
@pytest.mark.parametrize("eingabe", ["bewegung", "badge"])
def test_in_der_stoerung_werden_bewegung_und_badge_ignoriert(tuer, eingabe):
    stoerung_temperatur(tuer)
    getattr(tuer, eingabe)()
    tuer.tick(100)
    assert tuer.zustand is Zustand.STOERUNG


@pytest.mark.req("REQ-11")
@pytest.mark.parametrize("art", list(Betriebsart))
def test_ein_wechsel_der_betriebsart_hebt_die_stoerung_nicht_auf(tuer, art):
    stoerung_temperatur(tuer)
    tuer.setze_betriebsart(art)
    tuer.tick(100)
    assert tuer.zustand is Zustand.STOERUNG


@pytest.mark.req("REQ-11")
def test_die_stoerung_endet_nicht_von_selbst_wenn_die_temperatur_wieder_stimmt(tuer):
    stoerung_temperatur(tuer)
    tuer.temperatur(20)
    tuer.tick(100)
    assert tuer.zustand is Zustand.STOERUNG


# ---------- Quittieren ----------
@pytest.mark.req("REQ-11")
def test_quittieren_wird_abgelehnt_solange_die_temperatur_ausserhalb_liegt(tuer):
    stoerung_temperatur(tuer)
    assert tuer.quittieren() is False
    assert tuer.zustand is Zustand.STOERUNG
    assert tuer.stoerungsgrund == "Temperatur"


@pytest.mark.req("REQ-11")
def test_quittieren_wird_abgelehnt_solange_die_lichtschranke_belegt_ist(tuer):
    stoerung_hindernis(tuer, lichtschranke_bleibt_belegt=True)
    assert tuer.quittieren() is False
    assert tuer.zustand is Zustand.STOERUNG


@pytest.mark.req("REQ-11")
@pytest.mark.parametrize("ursache", ["Temperatur", "Hindernis"])
def test_nach_behobener_ursache_wird_quittiert_und_die_tuer_ist_offen(tuer, ursache):
    if ursache == "Temperatur":
        stoerung_temperatur(tuer)
        tuer.temperatur(20)
    else:
        stoerung_hindernis(tuer, lichtschranke_bleibt_belegt=True)
        tuer.lichtschranke(False)
    tuer.tick(OEFFNEN)
    assert tuer.quittieren() is True
    assert tuer.zustand is Zustand.OFFEN
    assert tuer.stoerungsgrund is None


@pytest.mark.req("REQ-11")
def test_nach_dem_quittieren_laeuft_die_offenhaltezeit_und_die_tuer_schliesst(tuer):
    stoerung_temperatur(tuer)
    tuer.temperatur(20)
    tuer.tick(OEFFNEN)
    tuer.quittieren()
    tuer.tick(HALTEN - 0.01)
    assert tuer.zustand is Zustand.OFFEN
    tuer.tick(0.01 + SCHLIESSEN)
    assert tuer.zustand is Zustand.GESCHLOSSEN


@pytest.mark.req("REQ-11")
def test_nach_dem_quittieren_beginnt_der_hinderniszaehler_neu(tuer):
    stoerung_hindernis(tuer)
    tuer.tick(OEFFNEN)
    tuer.quittieren()
    tuer.tick(HALTEN + 0.5)  # die Tür schliesst wieder
    hindernis(tuer)          # ein einzelnes Hindernis darf keine neue Störung auslösen
    assert tuer.zustand is Zustand.OEFFNET


@pytest.mark.req("REQ-11")
def test_quittieren_ohne_stoerung_aendert_nichts(tuer):
    assert tuer.quittieren() is False
    assert tuer.zustand is Zustand.GESCHLOSSEN


@pytest.mark.req("REQ-11")
def test_quittieren_waehrend_die_tuer_noch_auffaehrt(tuer):
    """Die Spezifikation sagt «danach ist die Tür offen»; hier fährt sie den Restweg noch auf.
    Geprüft wird: Sie erreicht OFFEN, ohne zu schliessen. (Offene Frage an die Fachseite, siehe DEFEKTE.md)"""
    stoerung_temperatur(tuer)
    tuer.temperatur(20)
    tuer.tick(1.0)  # halb offen
    assert tuer.quittieren() is True
    tuer.tick(1.0)
    assert tuer.zustand is Zustand.OFFEN
    assert tuer.oeffnungsgrad == 100
