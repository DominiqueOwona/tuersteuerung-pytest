# Gefundene Defekte

Jeder Defekt ist im zugehörigen Test mit `@pytest.mark.xfail(strict=True)` markiert.
`strict=True` bedeutet: Sobald der Defekt behoben ist, schlägt der Test als «XPASS» fehl
und erinnert daran, die Markierung zu entfernen.

## DEF-01: Offenhaltezeit von genau 60 s wird abgelehnt
| Feld | Inhalt |
|---|---|
| Anforderung | REQ-03: Offenhaltezeit 1 bis 60 s, **beide Grenzen eingeschlossen** |
| Gefunden mit | Grenzwertanalyse, `tests/test_grenzwerte.py::test_offenhaltezeit_im_gueltigen_bereich_wird_angenommen[60]` |
| Schritte | `Konfiguration(offenhaltezeit_s=60)` |
| Erwartet | Die Konfiguration wird angenommen. |
| Tatsächlich | `ValueError: Offenhaltezeit ausserhalb des Bereichs: 60 s` |
| Gegenprobe | 59,99 s wird angenommen, 60,01 s korrekt abgelehnt; die Untergrenze 1 s funktioniert. |
| Vermutete Ursache | Obergrenze mit `<` statt `<=` geprüft (Off-by-one an der Grenze). |
| Schweregrad | Mittel: Der grösste zulässige Wert ist nicht einstellbar; kein Sicherheitsrisiko. |
| Status | Offen |

## DEF-02: Hinderniszähler wird nach vollständigem Schliessen nicht zurückgesetzt
| Feld | Inhalt |
|---|---|
| Anforderung | REQ-07: Drei Hindernisse **in Folge** führen zur Störung; ein vollständiges Schliessen setzt den Zähler zurück. |
| Gefunden mit | Zustandsübergangstest über mehrere Zyklen, `tests/test_zustaende.py::test_hinderniszaehler_wird_nach_vollstaendigem_schliessen_zurueckgesetzt` |
| Schritte | Drei normale Zyklen, in jedem genau **ein** Hindernis beim Schliessen; die Tür schliesst danach jeweils vollständig. |
| Erwartet | Nach jedem Zyklus GESCHLOSSEN, Zykluszähler 3, keine Störung. |
| Tatsächlich | Im 3. Zyklus geht die Tür in STOERUNG «Hindernis». |
| Gegenprobe | Drei Hindernisse im selben Schliessvorgang → Störung (korrekt); zwei Hindernisse → keine Störung (korrekt). |
| Bestätigt im Dauerlauf | `tests/test_dauer.py::test_dauerlauf_mit_vereinzelten_hindernissen_bleibt_ohne_stoerung`: ein Hindernis alle 1000 Zyklen führt in **Zyklus 3000** zur Störung. |
| Vermutete Ursache | Der Zähler wird nur beim Quittieren zurückgesetzt, nicht beim Erreichen von GESCHLOSSEN. |
| Schweregrad | **Hoch**: Im normalen Betrieb (z. B. Eingang mit viel Durchgang) fällt die Tür nach drei vereinzelten Hindernissen in Störung und bleibt offen, bis jemand quittiert. Nach Tagen oder Wochen tritt der Fehler sicher auf. |
| Status | Offen |

# Offene Fragen an die Fachseite (keine Defekte)

## FRAGE-01: Quittieren, während die Tür in der Störung noch auffährt
| Feld | Inhalt |
|---|---|
| Anforderung | REQ-11: «danach ist die Tür offen und die Offenhaltezeit läuft» |
| Beobachtung | Wird quittiert, bevor die Tür ganz offen ist, fährt sie zuerst den Restweg auf (Zustand OEFFNET) und ist erst dann OFFEN. |
| Frage | Ist «danach» sofort gemeint, oder genügt es, dass die Tür ohne zu schliessen ganz öffnet? |
| Test | `tests/test_stoerung.py::test_quittieren_waehrend_die_tuer_noch_auffaehrt` prüft das heutige, plausible Verhalten. Er wird angepasst, sobald die Antwort vorliegt. |
