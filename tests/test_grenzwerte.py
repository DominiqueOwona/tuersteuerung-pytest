"""Grenzwertanalyse: REQ-03 (Offenhaltezeit), REQ-10 (Betriebstemperatur), REQ-13 (simulierte Zeit).

Methode: Dreipunkt-Grenzwertanalyse nach ISTQB. Für jede Grenze wird der Wert
knapp darunter, die Grenze selbst und der Wert knapp darüber geprüft.
"""
import pytest

from tuersteuerung import Konfiguration, Tuersteuerung, Zustand


# ---------- REQ-03: Offenhaltezeit 1 bis 60 s, beide Grenzen eingeschlossen ----------
@pytest.mark.req("REQ-03")
@pytest.mark.parametrize(
    "sekunden",
    [
        1,
        1.01,
        5,
        59.99,
        pytest.param(
            60,
            marks=pytest.mark.xfail(strict=True, raises=ValueError, reason="DEF-01: Obergrenze 60 s wird abgelehnt"),
        ),
    ],
)
def test_offenhaltezeit_im_gueltigen_bereich_wird_angenommen(sekunden):
    k = Konfiguration(offenhaltezeit_s=sekunden)
    assert k.offenhaltezeit_s == sekunden


@pytest.mark.req("REQ-03")
@pytest.mark.parametrize("sekunden", [0.99, 60.01, 0, -5])
def test_offenhaltezeit_ausserhalb_des_bereichs_wird_abgelehnt(sekunden):
    with pytest.raises(ValueError):
        Konfiguration(offenhaltezeit_s=sekunden)


# ---------- REQ-10: Betriebstemperatur -20 bis +50 °C, Grenzen eingeschlossen ----------
@pytest.mark.req("REQ-10")
@pytest.mark.parametrize("grad", [-20, -19.99, 20, 49.99, 50])
def test_temperatur_im_bereich_loest_keine_stoerung_aus(tuer, grad):
    tuer.temperatur(grad)
    assert tuer.zustand is Zustand.GESCHLOSSEN
    assert tuer.stoerungsgrund is None


@pytest.mark.req("REQ-10")
@pytest.mark.parametrize("grad", [-20.01, 50.01, -40, 80])
def test_temperatur_ausserhalb_loest_stoerung_temperatur_aus(tuer, grad):
    tuer.temperatur(grad)
    assert tuer.zustand is Zustand.STOERUNG
    assert tuer.stoerungsgrund == "Temperatur"


# ---------- REQ-13: Die simulierte Zeit läuft nicht rückwärts ----------
@pytest.mark.req("REQ-13")
@pytest.mark.parametrize("sekunden", [-1, -0.01])
def test_negative_zeit_wird_abgelehnt(tuer, sekunden):
    with pytest.raises(ValueError):
        tuer.tick(sekunden)


@pytest.mark.req("REQ-13")
def test_null_sekunden_aendern_nichts():
    tuer = Tuersteuerung()
    tuer.bewegung()
    tuer.tick(1.0)
    vorher = (tuer.zustand, tuer.oeffnungsgrad)
    tuer.tick(0)
    assert (tuer.zustand, tuer.oeffnungsgrad) == vorher
