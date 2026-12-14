# Türsteuerung: anforderungsbasierte Tests mit pytest

Lernprojekt, um **Python und pytest** an einem Thema aus der Industrie anzuwenden:
die Steuerung einer automatischen Schiebetür, als Simulation.

## Worum es geht
- **Testobjekt**: eine simulierte Türsteuerung (`src/tuersteuerung/`) mit Zuständen, Sensoren
  (Bewegungsmelder, Lichtschranke, Temperatur), Betriebsarten und Störungen.
  Die Zeit ist simuliert, damit auch **Dauer- und Lebensdauertests** (500 000 Zyklen) in Sekunden laufen.
- **Anforderungen**: [`SPEZIFIKATION.md`](SPEZIFIKATION.md), 13 Anforderungen mit IDs (REQ-01 bis REQ-13).
- **Tests**: `tests/`, je Test die geprüfte Anforderung. Methoden: Grenzwertanalyse,
  Zustandsübergangstests, Parametrisierung, Dauertests.
- **Abweichungen**: Die Steuerung enthält absichtlich Fehler. Gefundene Fehler werden in
  `DEFEKTE.md` beschrieben und im Test mit `xfail(strict=True)` markiert.

## Ausführen
```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest -m "not dauertest"   # schnelle Tests
.venv\Scripts\python -m pytest -m dauertest         # Dauertests
```

## CI
GitHub Actions (`.github/workflows/tests.yml`) führt die schnellen Tests und die Dauertests
mit Python 3.11 und 3.13 aus und legt die JUnit-Berichte als Artefakt ab.

## Rückverfolgbarkeit
Jeder Test trägt einen Marker `@pytest.mark.req("REQ-xx")`. Daraus entsteht bei jedem Lauf eine Matrix
Anforderung → Tests → Ergebnis (am Ende der pytest-Ausgabe; als Markdown mit `--rv-bericht berichte/rueckverfolgbarkeit.md`,
in der CI als Artefakt). `tests/test_rueckverfolgbarkeit.py` schlägt fehl, wenn eine Anforderung keinen Test hat
oder ein Test auf eine unbekannte Anforderung verweist.

## Stand
Gesamt: 68 bestanden, 3 xfail (2 bekannte Defekte, DEF-02 zweimal nachgewiesen). Details: [DEFEKTE.md](DEFEKTE.md).

| Anforderung | Tests | Ergebnis |
|---|---|---|
| REQ-01 | `test_grundzustand.py` | bestanden |
| REQ-02, REQ-04 | `test_oeffnen_schliessen.py` | bestanden |
| REQ-03 | `test_grenzwerte.py` | **DEF-01** (Obergrenze 60 s abgelehnt) |
| REQ-10, REQ-13 | `test_grenzwerte.py` | bestanden |
| REQ-05, REQ-06, REQ-08, REQ-09 | `test_zustaende.py` | bestanden |
| REQ-07 | `test_zustaende.py` | **DEF-02** (Hinderniszähler nicht zurückgesetzt) |
| REQ-11 | `test_stoerung.py` | bestanden; eine offene Frage zur Spezifikation (FRAGE-01) |
| REQ-12 | `test_dauer.py` | bestanden: schneller Grenztest (Intervall 10) und 500 000 echte Zyklen in rund 1,2 s |
| alle | `test_rueckverfolgbarkeit.py` | jede Anforderung hat mindestens einen Test (Gegenprobe mit einer erfundenen REQ-14: schlägt wie erwartet fehl) |
| REQ-07 im Dauerlauf | `test_dauer.py` | **DEF-02** bestätigt: Störung in Zyklus 3000 bei einem Hindernis alle 1000 Zyklen |
