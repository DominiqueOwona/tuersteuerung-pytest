"""REQ-02 und REQ-04: Öffnen, Offenhalten, Schliessen, Zykluszähler."""
import pytest

from tuersteuerung import Konfiguration, Tuersteuerung, Zustand


# ---------- REQ-02: Öffnen ----------
@pytest.mark.req("REQ-02")
def test_bewegung_startet_oeffnen(tuer):
    tuer.bewegung()
    assert tuer.zustand is Zustand.OEFFNET


@pytest.mark.req("REQ-02")
def test_nach_1_s_halb_offen(tuer):
    tuer.bewegung()
    tuer.tick(1.0)
    assert tuer.zustand is Zustand.OEFFNET
    assert tuer.oeffnungsgrad == 50


@pytest.mark.req("REQ-02")
def test_nach_1_99_s_noch_nicht_offen(tuer):
    tuer.bewegung()
    tuer.tick(1.99)
    # oeffnungsgrad ist auf ganze Prozent gerundet (99,5 % ergibt 100): daher den Zustand prüfen
    assert tuer.zustand is Zustand.OEFFNET


@pytest.mark.req("REQ-02")
def test_nach_genau_2_s_offen(tuer):
    tuer.bewegung()
    tuer.tick(1.99)
    tuer.tick(0.01)
    assert tuer.zustand is Zustand.OFFEN
    assert tuer.oeffnungsgrad == 100


# ---------- REQ-04: Offenhalten und Schliessen ----------
@pytest.mark.req("REQ-04")
def test_bleibt_offen_bis_die_offenhaltezeit_abgelaufen_ist(tuer):
    tuer.bewegung()
    tuer.tick(2.0)
    tuer.tick(4.99)
    assert tuer.zustand is Zustand.OFFEN
    tuer.tick(0.01)
    assert tuer.zustand is Zustand.SCHLIESST


@pytest.mark.req("REQ-04")
def test_schliessen_dauert_3_s(tuer):
    tuer.bewegung()
    tuer.tick(2.0 + 5.0)
    tuer.tick(2.99)
    assert tuer.zustand is Zustand.SCHLIESST
    tuer.tick(0.01)
    assert tuer.zustand is Zustand.GESCHLOSSEN
    assert tuer.oeffnungsgrad == 0


@pytest.mark.req("REQ-04")
def test_eigene_offenhaltezeit_wird_eingehalten():
    tuer = Tuersteuerung(Konfiguration(offenhaltezeit_s=10))
    tuer.bewegung()
    tuer.tick(2.0 + 9.99)
    assert tuer.zustand is Zustand.OFFEN
    tuer.tick(0.01)
    assert tuer.zustand is Zustand.SCHLIESST


# ---------- REQ-04: Zykluszähler ----------
@pytest.mark.req("REQ-04")
def test_ein_vollstaendiger_zyklus_erhoeht_den_zaehler_um_1(tuer, zyklus):
    zyklus(tuer)
    assert tuer.zyklen == 1


@pytest.mark.req("REQ-04")
def test_ein_unvollstaendiger_zyklus_zaehlt_nicht(tuer):
    tuer.bewegung()
    tuer.tick(2.0 + 5.0 + 2.99)  # Tür ist fast, aber nicht ganz zu
    assert tuer.zustand is Zustand.SCHLIESST
    assert tuer.zyklen == 0
