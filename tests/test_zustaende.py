"""Zustandsübergangstests: REQ-05 bis REQ-09.

Übergangstabelle (Zustand + Ereignis -> erwarteter Folgezustand), je Zeile mindestens ein Test:

| Zustand    | Ereignis                     | Erwartet                          | Anforderung |
|------------|------------------------------|-----------------------------------|-------------|
| SCHLIESST  | Bewegung                     | OEFFNET (Reversieren)             | REQ-05      |
| OFFEN      | Bewegung                     | OFFEN, Offenhaltezeit neu         | REQ-05      |
| OEFFNET    | Bewegung                     | OEFFNET (unverändert)             | REQ-05      |
| SCHLIESST  | Lichtschranke belegt         | OEFFNET (Hindernis)               | REQ-06      |
| OFFEN      | Lichtschranke belegt         | OFFEN, solange belegt             | REQ-06      |
| OFFEN      | Lichtschranke wieder frei    | OFFEN, Offenhaltezeit neu         | REQ-06      |
| GESCHLOSSEN| Lichtschranke belegt         | GESCHLOSSEN (unverändert)         | REQ-06      |
| SCHLIESST  | 3. Hindernis in Folge        | STOERUNG «Hindernis»              | REQ-07      |
| GESCHLOSSEN| Hinderniszähler              | zurückgesetzt                     | REQ-07      |
| GESCHLOSSEN| Bewegung im Nachtbetrieb     | GESCHLOSSEN (ignoriert)           | REQ-08      |
| GESCHLOSSEN| Badge (jede Betriebsart)     | OEFFNET                           | REQ-08      |
| beliebig   | Betriebsart «Dauer auf»      | OFFEN, schliesst nicht            | REQ-09      |
| OFFEN      | Wechsel zurück auf Automatik | Offenhaltezeit, dann SCHLIESST    | REQ-09      |
"""
import pytest

from hilfen import HALTEN, OEFFNEN, SCHLIESSEN, bis_offen, bis_schliessen, hindernis
from tuersteuerung import Betriebsart, Zustand


# ---------- REQ-05: Bewegung ----------
@pytest.mark.req("REQ-05")
def test_bewegung_beim_schliessen_reversiert(tuer):
    bis_schliessen(tuer)
    tuer.bewegung()
    assert tuer.zustand is Zustand.OEFFNET


@pytest.mark.req("REQ-05")
def test_reversieren_oeffnet_nur_den_restweg(tuer):
    bis_schliessen(tuer, schon_geschlossen_s=1.5)  # halb zu: 50 %
    assert tuer.oeffnungsgrad == 50
    tuer.bewegung()
    tuer.tick(0.99)  # der halbe Weg braucht 1 s
    assert tuer.zustand is Zustand.OEFFNET
    tuer.tick(0.01)
    assert tuer.zustand is Zustand.OFFEN


@pytest.mark.req("REQ-05")
def test_bewegung_bei_offener_tuer_startet_offenhaltezeit_neu(tuer):
    bis_offen(tuer)
    tuer.tick(4.0)
    tuer.bewegung()
    tuer.tick(4.99)
    assert tuer.zustand is Zustand.OFFEN
    tuer.tick(0.01)
    assert tuer.zustand is Zustand.SCHLIESST


@pytest.mark.req("REQ-05")
def test_bewegung_waehrend_des_oeffnens_aendert_nichts(tuer):
    tuer.bewegung()
    tuer.tick(1.0)
    tuer.bewegung()
    assert tuer.zustand is Zustand.OEFFNET
    tuer.tick(1.0)
    assert tuer.zustand is Zustand.OFFEN


# ---------- REQ-06: Lichtschranke ----------
@pytest.mark.req("REQ-06")
def test_lichtschranke_beim_schliessen_reversiert(tuer):
    bis_schliessen(tuer)
    tuer.lichtschranke(True)
    assert tuer.zustand is Zustand.OEFFNET


@pytest.mark.req("REQ-06")
def test_belegte_lichtschranke_haelt_die_tuer_offen(tuer):
    bis_offen(tuer)
    tuer.lichtschranke(True)
    tuer.tick(100)
    assert tuer.zustand is Zustand.OFFEN


@pytest.mark.req("REQ-06")
def test_offenhaltezeit_beginnt_neu_wenn_lichtschranke_frei_wird(tuer):
    bis_offen(tuer)
    tuer.lichtschranke(True)
    tuer.tick(100)
    tuer.lichtschranke(False)
    tuer.tick(4.99)
    assert tuer.zustand is Zustand.OFFEN
    tuer.tick(0.01)
    assert tuer.zustand is Zustand.SCHLIESST


@pytest.mark.req("REQ-06")
def test_lichtschranke_bei_geschlossener_tuer_oeffnet_nicht(tuer):
    tuer.lichtschranke(True)
    tuer.tick(10)
    assert tuer.zustand is Zustand.GESCHLOSSEN


# ---------- REQ-07: Hindernisse in Folge ----------
@pytest.mark.req("REQ-07")
def test_drei_hindernisse_im_selben_schliessvorgang_fuehren_zur_stoerung(tuer):
    bis_schliessen(tuer, schon_geschlossen_s=0.5)
    for nummer in range(1, 4):
        assert tuer.zustand is Zustand.SCHLIESST, f"vor Hindernis {nummer}"
        hindernis(tuer)
        tuer.tick(OEFFNEN + HALTEN)  # wieder auf, offen halten, erneut schliessen
    assert tuer.zustand is Zustand.STOERUNG
    assert tuer.stoerungsgrund == "Hindernis"


@pytest.mark.req("REQ-07")
def test_zwei_hindernisse_fuehren_nicht_zur_stoerung(tuer):
    bis_schliessen(tuer, schon_geschlossen_s=0.5)
    for _ in range(2):
        hindernis(tuer)
        tuer.tick(OEFFNEN + HALTEN)
    tuer.tick(SCHLIESSEN)
    assert tuer.zustand is Zustand.GESCHLOSSEN
    assert tuer.zyklen == 1


@pytest.mark.req("REQ-07")
@pytest.mark.xfail(strict=True, reason="DEF-02: Hinderniszähler wird beim vollständigen Schliessen nicht zurückgesetzt")
def test_hinderniszaehler_wird_nach_vollstaendigem_schliessen_zurueckgesetzt(tuer):
    # je ein Hindernis in drei verschiedenen Zyklen: das sind keine drei «in Folge»
    for _ in range(3):
        bis_schliessen(tuer)
        hindernis(tuer)
        tuer.tick(OEFFNEN + HALTEN + SCHLIESSEN)
        assert tuer.zustand is Zustand.GESCHLOSSEN
    assert tuer.zyklen == 3


# ---------- REQ-08: Nachtbetrieb und Badge ----------
@pytest.mark.req("REQ-08")
def test_nachtbetrieb_ignoriert_bewegung(tuer):
    tuer.setze_betriebsart(Betriebsart.NACHT)
    tuer.bewegung()
    tuer.tick(10)
    assert tuer.zustand is Zustand.GESCHLOSSEN


@pytest.mark.req("REQ-08")
@pytest.mark.parametrize("art", [Betriebsart.NACHT, Betriebsart.AUTOMATIK])
def test_badge_oeffnet_in_jeder_betriebsart(tuer, art):
    tuer.setze_betriebsart(art)
    tuer.badge()
    assert tuer.zustand is Zustand.OEFFNET


@pytest.mark.req("REQ-08")
def test_im_nachtbetrieb_schliesst_die_tuer_nach_dem_badge_wieder(tuer):
    tuer.setze_betriebsart(Betriebsart.NACHT)
    tuer.badge()
    tuer.tick(OEFFNEN + HALTEN + SCHLIESSEN)
    assert tuer.zustand is Zustand.GESCHLOSSEN
    assert tuer.zyklen == 1


# ---------- REQ-09: Dauer auf ----------
@pytest.mark.req("REQ-09")
def test_dauer_auf_oeffnet_und_bleibt_offen(tuer):
    tuer.setze_betriebsart(Betriebsart.DAUER_AUF)
    tuer.tick(1000)
    assert tuer.zustand is Zustand.OFFEN
    assert tuer.oeffnungsgrad == 100


@pytest.mark.req("REQ-09")
def test_nach_dauer_auf_gilt_wieder_die_offenhaltezeit(tuer):
    tuer.setze_betriebsart(Betriebsart.DAUER_AUF)
    tuer.tick(1000)
    tuer.setze_betriebsart(Betriebsart.AUTOMATIK)
    tuer.tick(4.99)
    assert tuer.zustand is Zustand.OFFEN
    tuer.tick(0.01 + SCHLIESSEN)
    assert tuer.zustand is Zustand.GESCHLOSSEN
