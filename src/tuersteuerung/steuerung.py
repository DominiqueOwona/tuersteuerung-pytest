"""Simulierte Steuerung einer automatischen Schiebetür.

Das ist das Testobjekt dieses Projekts. Es bildet eine echte Türsteuerung stark
vereinfacht nach: Zustände, Sensoren, Betriebsarten, Störungen und eine simulierte
Zeit (``tick``), damit sich auch Dauer- und Lebensdauertests in Sekunden ausführen lassen.

Die Anforderungen stehen in ``SPEZIFIKATION.md``. Die Steuerung enthält absichtlich
Abweichungen von der Spezifikation: Die Tests sollen sie finden.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

_EPS = 1e-9


class Zustand(Enum):
    GESCHLOSSEN = "geschlossen"
    OEFFNET = "öffnet"
    OFFEN = "offen"
    SCHLIESST = "schliesst"
    STOERUNG = "Störung"


class Betriebsart(Enum):
    AUTOMATIK = "Automatik"
    DAUER_AUF = "Dauer auf"
    NACHT = "Nacht"


@dataclass(frozen=True)
class Konfiguration:
    """Parameter der Tür (Zeiten in Sekunden, Temperaturen in °C)."""

    oeffnungsdauer_s: float = 2.0
    schliessdauer_s: float = 3.0
    offenhaltezeit_s: float = 5.0
    max_hindernisse: int = 3
    temp_min_c: float = -20.0
    temp_max_c: float = 50.0
    wartungsintervall_zyklen: int = 500_000

    def __post_init__(self) -> None:
        if not (1 <= self.offenhaltezeit_s < 60):
            raise ValueError(f"Offenhaltezeit ausserhalb des Bereichs: {self.offenhaltezeit_s} s")
        if self.oeffnungsdauer_s <= 0 or self.schliessdauer_s <= 0:
            raise ValueError("Öffnungs- und Schliessdauer müssen grösser als 0 sein")
        if self.max_hindernisse < 1:
            raise ValueError("max_hindernisse muss mindestens 1 sein")


class Tuersteuerung:
    """Steuerung einer automatischen Schiebetür mit simulierter Zeit."""

    def __init__(self, konfiguration: Konfiguration | None = None) -> None:
        self.k = konfiguration or Konfiguration()
        self.zustand = Zustand.GESCHLOSSEN
        self.betriebsart = Betriebsart.AUTOMATIK
        self.zyklen = 0
        self.temperatur_c = 20.0
        self.stoerungsgrund: str | None = None
        self.protokoll: list[str] = []
        self._position = 0.0          # 0.0 = geschlossen, 1.0 = ganz offen
        self._halten = 0.0            # verbleibende Offenhaltezeit
        self._lichtschranke = False
        self._hindernisse = 0
        self._zeit = 0.0

    # ------------------------------------------------------------------ Abfragen
    @property
    def oeffnungsgrad(self) -> int:
        """Öffnung in Prozent (0 = geschlossen, 100 = ganz offen)."""
        return round(self._position * 100)

    @property
    def wartung_faellig(self) -> bool:
        return self.zyklen >= self.k.wartungsintervall_zyklen

    @property
    def zeit_s(self) -> float:
        return self._zeit

    # ------------------------------------------------------------------ Eingänge
    def bewegung(self) -> None:
        """Der Bewegungsmelder erkennt eine Person."""
        if self.zustand is Zustand.STOERUNG:
            return
        if self.betriebsart is Betriebsart.NACHT:
            self._log("Bewegung ignoriert (Nachtbetrieb)")
            return
        self._oeffnen("Bewegung")

    def badge(self) -> None:
        """Ein berechtigter Badge wird vorgehalten (öffnet in jeder Betriebsart)."""
        if self.zustand is Zustand.STOERUNG:
            return
        self._oeffnen("Badge")

    def lichtschranke(self, belegt: bool) -> None:
        """Die Lichtschranke im Durchgang meldet belegt oder frei."""
        war_belegt, self._lichtschranke = self._lichtschranke, belegt
        if self.zustand is Zustand.STOERUNG:
            return
        if belegt and self.zustand is Zustand.SCHLIESST:
            self._hindernisse += 1
            self._log(f"Hindernis beim Schliessen ({self._hindernisse})")
            if self._hindernisse >= self.k.max_hindernisse:
                self._stoerung("Hindernis")
            else:
                self.zustand = Zustand.OEFFNET
        elif war_belegt and not belegt and self.zustand is Zustand.OFFEN:
            self._halten = self.k.offenhaltezeit_s

    def temperatur(self, grad_c: float) -> None:
        """Neuer Messwert des Temperaturfühlers."""
        self.temperatur_c = grad_c
        if not (self.k.temp_min_c <= grad_c <= self.k.temp_max_c) and self.zustand is not Zustand.STOERUNG:
            self._stoerung("Temperatur")

    def setze_betriebsart(self, art: Betriebsart) -> None:
        alt, self.betriebsart = self.betriebsart, art
        self._log(f"Betriebsart {alt.value} -> {art.value}")
        if self.zustand is Zustand.STOERUNG:
            return
        if art is Betriebsart.DAUER_AUF:
            self._oeffnen("Dauer auf")
        elif alt is Betriebsart.DAUER_AUF and self.zustand is Zustand.OFFEN:
            self._halten = self.k.offenhaltezeit_s

    def quittieren(self) -> bool:
        """Störung quittieren. Gibt True zurück, wenn die Störung aufgehoben wurde."""
        if self.zustand is not Zustand.STOERUNG:
            return False
        temp_ok = self.k.temp_min_c <= self.temperatur_c <= self.k.temp_max_c
        if not temp_ok or self._lichtschranke:
            self._log("Quittieren abgelehnt: Ursache besteht noch")
            return False
        self._log(f"Störung quittiert ({self.stoerungsgrund})")
        self.stoerungsgrund = None
        self._hindernisse = 0
        self._halten = self.k.offenhaltezeit_s
        self.zustand = Zustand.OFFEN if self._position >= 1 - _EPS else Zustand.OEFFNET
        return True

    # ------------------------------------------------------------------ Zeit
    def tick(self, sekunden: float) -> None:
        """Lässt die simulierte Zeit um ``sekunden`` laufen."""
        if sekunden < 0:
            raise ValueError("Die Zeit läuft nicht rückwärts")
        rest = float(sekunden)
        while rest > _EPS:
            weiter = self._schritt(rest)
            if weiter is None:
                break
            rest = weiter
        self._zeit += sekunden

    # ------------------------------------------------------------------ intern
    def _schritt(self, rest: float) -> float | None:
        """Bearbeitet die aktuelle Phase. Gibt die übrige Zeit zurück, oder None im Ruhezustand."""
        z = self.zustand
        if z is Zustand.OEFFNET or z is Zustand.STOERUNG:
            noetig = (1 - self._position) * self.k.oeffnungsdauer_s
            if rest < noetig - _EPS:
                self._position += rest / self.k.oeffnungsdauer_s
                return 0.0
            self._position = 1.0
            if z is Zustand.STOERUNG:
                return None
            self.zustand = Zustand.OFFEN
            self._halten = self.k.offenhaltezeit_s
            self._log("offen")
            return rest - noetig
        if z is Zustand.OFFEN:
            if self.betriebsart is Betriebsart.DAUER_AUF or self._lichtschranke:
                return None
            if rest < self._halten - _EPS:
                self._halten -= rest
                return 0.0
            uebrig = rest - self._halten
            self._halten = 0.0
            self.zustand = Zustand.SCHLIESST
            self._log("schliesst")
            return uebrig
        if z is Zustand.SCHLIESST:
            noetig = self._position * self.k.schliessdauer_s
            if rest < noetig - _EPS:
                self._position -= rest / self.k.schliessdauer_s
                return 0.0
            self._position = 0.0
            self.zustand = Zustand.GESCHLOSSEN
            self.zyklen += 1
            self._log("geschlossen")
            return rest - noetig
        return None  # GESCHLOSSEN: nichts zu tun

    def _oeffnen(self, ausloeser: str) -> None:
        if self.zustand in (Zustand.GESCHLOSSEN, Zustand.SCHLIESST):
            self.zustand = Zustand.OEFFNET
            self._log(f"öffnet ({ausloeser})")
        elif self.zustand is Zustand.OFFEN:
            self._halten = self.k.offenhaltezeit_s

    def _stoerung(self, grund: str) -> None:
        self.zustand = Zustand.STOERUNG
        self.stoerungsgrund = grund
        self._log(f"STÖRUNG: {grund}")

    def _log(self, text: str) -> None:
        if len(self.protokoll) < 10_000:
            self.protokoll.append(f"{self._zeit:10.2f} s  {text}")
