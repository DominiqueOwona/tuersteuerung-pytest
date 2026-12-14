"""Hilfsfunktionen, die mehrere Testdateien nutzen (Standardzeiten aus der Spezifikation)."""
from tuersteuerung import Tuersteuerung, Zustand

OEFFNEN, HALTEN, SCHLIESSEN = 2.0, 5.0, 3.0


def bis_offen(tuer: Tuersteuerung) -> None:
    tuer.bewegung()
    tuer.tick(OEFFNEN)
    assert tuer.zustand is Zustand.OFFEN


def bis_schliessen(tuer: Tuersteuerung, schon_geschlossen_s: float = 1.5) -> None:
    """Bringt die Tür in den Zustand SCHLIESST, mitten in der Bewegung."""
    bis_offen(tuer)
    tuer.tick(HALTEN + schon_geschlossen_s)
    assert tuer.zustand is Zustand.SCHLIESST


def hindernis(tuer: Tuersteuerung) -> None:
    """Lichtschranke kurz belegt und wieder frei (eine Person geht durch)."""
    tuer.lichtschranke(True)
    tuer.lichtschranke(False)
