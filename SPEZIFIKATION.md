# Spezifikation: Steuerung einer automatischen Schiebetür

Testobjekt: `src/tuersteuerung/steuerung.py` (Simulation, keine echte Hardware).
Jede Anforderung hat eine ID. Jeder Test nennt die ID, die er prüft.

| ID | Anforderung |
|---|---|
| REQ-01 | Nach dem Einschalten ist die Tür **geschlossen**, in der Betriebsart **Automatik**, der Zykluszähler steht auf **0**. |
| REQ-02 | Meldet der Bewegungsmelder in der Betriebsart Automatik eine Person, **öffnet** die Tür. Das vollständige Öffnen dauert die **Öffnungsdauer** (Standard 2 s). |
| REQ-03 | Die **Offenhaltezeit** beträgt standardmässig 5 s und ist von **1 bis 60 s (beide Grenzen eingeschlossen)** einstellbar. Werte ausserhalb dieses Bereichs werden mit `ValueError` abgelehnt. |
| REQ-04 | Nach Ablauf der Offenhaltezeit **schliesst** die Tür; das dauert die **Schliessdauer** (Standard 3 s). Ein vollständiger Zyklus (geschlossen → offen → geschlossen) erhöht den **Zykluszähler um 1**. |
| REQ-05 | Erkennt der Bewegungsmelder während des Schliessens eine Person, **reversiert** die Tür und öffnet wieder. Während die Tür offen ist, beginnt die Offenhaltezeit bei jeder Bewegung neu. |
| REQ-06 | Ist die **Lichtschranke** während des Schliessens belegt, reversiert die Tür (Hindernis). Ist sie belegt, während die Tür offen ist, bleibt die Tür offen; die Offenhaltezeit beginnt neu, sobald die Lichtschranke frei ist. |
| REQ-07 | **Drei Hindernisse in Folge** führen zur Störung «Hindernis». «In Folge» heisst: ohne dass die Tür dazwischen vollständig geschlossen hat. Ein vollständiges Schliessen setzt den Hinderniszähler zurück. |
| REQ-08 | Im **Nachtbetrieb** wird der Bewegungsmelder ignoriert; ein berechtigter **Badge** öffnet die Tür (in jeder Betriebsart). |
| REQ-09 | In der Betriebsart **Dauer auf** öffnet die Tür und bleibt offen. Nach dem Wechsel in eine andere Betriebsart gilt wieder die Offenhaltezeit. |
| REQ-10 | Die zulässige **Betriebstemperatur** reicht von **−20 °C bis +50 °C (Grenzen eingeschlossen)**. Ausserhalb dieses Bereichs geht die Tür in die Störung «Temperatur». |
| REQ-11 | Bei einer **Störung** fährt die Tür in die Offenstellung (Fluchtweg) und reagiert weder auf Bewegung noch auf Badge. **Quittieren** ist nur möglich, wenn die Ursache behoben ist (Temperatur im Bereich, Lichtschranke frei); danach ist die Tür offen und die Offenhaltezeit läuft. |
| REQ-12 | Ab **500 000 Zyklen** meldet die Steuerung «Wartung fällig». |
| REQ-13 | Die simulierte Zeit (`tick`) läuft nicht rückwärts: ein negativer Wert wird mit `ValueError` abgelehnt. |

## Schnittstelle (Kurzfassung)
- Eingänge: `bewegung()`, `badge()`, `lichtschranke(belegt)`, `temperatur(grad_c)`, `setze_betriebsart(art)`, `quittieren()`
- Zeit: `tick(sekunden)`
- Abfragen: `zustand`, `betriebsart`, `oeffnungsgrad` (0–100 %), `zyklen`, `wartung_faellig`, `stoerungsgrund`, `protokoll`
- Konfiguration: `Konfiguration(oeffnungsdauer_s, schliessdauer_s, offenhaltezeit_s, max_hindernisse, temp_min_c, temp_max_c, wartungsintervall_zyklen)`
