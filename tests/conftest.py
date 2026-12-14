"""Gemeinsame Fixtures und die Rückverfolgbarkeitsmatrix (Anforderung -> Tests -> Ergebnis)."""
import re
from collections import defaultdict
from pathlib import Path

import pytest

from tuersteuerung import Tuersteuerung, Zustand

SPEZIFIKATION = Path(__file__).resolve().parent.parent / "SPEZIFIKATION.md"


# ====================================================================== Fixtures
@pytest.fixture
def tuer() -> Tuersteuerung:
    """Eine frisch eingeschaltete Tür mit Standardkonfiguration (neu für jeden Test)."""
    return Tuersteuerung()


@pytest.fixture
def zyklus():
    """Liefert eine Funktion, die einen vollständigen Zyklus ausführt:
    Bewegung, öffnen, offen halten, schliessen."""

    def _zyklus(tuer: Tuersteuerung) -> None:
        k = tuer.k
        tuer.bewegung()
        tuer.tick(k.oeffnungsdauer_s + k.offenhaltezeit_s + k.schliessdauer_s)
        assert tuer.zustand is Zustand.GESCHLOSSEN

    return _zyklus


# ====================================================================== Rückverfolgbarkeit
def anforderungen_aus_spezifikation() -> list[str]:
    text = SPEZIFIKATION.read_text(encoding="utf-8")
    return sorted(set(re.findall(r"^\| (REQ-\d{2}) \|", text, flags=re.M)))


def pytest_configure(config):
    config.stash[_RV] = {"tests": defaultdict(list), "ohne_marker": []}


_RV = pytest.StashKey[dict]()


@pytest.hookimpl(tryfirst=True)  # vor der Abwahl mit -m, damit auch abgewählte Tests zählen
def pytest_collection_modifyitems(config, items):
    rv = config.stash[_RV]
    for item in items:
        if item.get_closest_marker("meta"):
            continue
        ids = [m.args[0] for m in item.iter_markers("req")]
        if not ids:
            rv["ohne_marker"].append(item.nodeid)
        for req in ids:
            rv["tests"][req].append(item.nodeid)


def _ergebnisse(terminalreporter) -> dict[str, str]:
    """nodeid -> bestanden | fehlgeschlagen | xfail | xpass | übersprungen"""
    namen = {"passed": "bestanden", "failed": "fehlgeschlagen", "error": "fehlgeschlagen",
             "xfailed": "xfail", "xpassed": "xpass", "skipped": "übersprungen"}
    out = {}
    for schluessel, name in namen.items():
        for rep in terminalreporter.stats.get(schluessel, []):
            if getattr(rep, "nodeid", None) and (rep.when == "call" or name != "bestanden"):
                out.setdefault(rep.nodeid, name)
    return out


def _zeilen(config, ergebnisse):
    rv = config.stash[_RV]
    for req in anforderungen_aus_spezifikation():
        tests = rv["tests"].get(req, [])
        zaehler = defaultdict(int)
        for nodeid in tests:
            zaehler[ergebnisse.get(nodeid, "nicht ausgeführt")] += 1
        if not tests:
            status = "KEIN TEST"
        elif zaehler.get("fehlgeschlagen") or zaehler.get("xpass"):
            status = "FEHLGESCHLAGEN"
        elif zaehler.get("xfail"):
            status = "Defekt bekannt"
        elif zaehler.get("bestanden") == len(tests):
            status = "bestanden"
        else:
            status = "teilweise ausgeführt"
        detail = ", ".join(f"{n} {k}" for k, n in sorted(zaehler.items()))
        yield req, len(tests), status, detail


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    ergebnisse = _ergebnisse(terminalreporter)
    zeilen = list(_zeilen(config, ergebnisse))
    tr = terminalreporter
    tr.section("Rückverfolgbarkeit: SPEZIFIKATION.md -> Tests")
    for req, anzahl, status, detail in zeilen:
        farbe = {"bestanden": {"green": True}, "Defekt bekannt": {"yellow": True}}.get(status, {"red": True})
        tr.write_line(f"{req}  {anzahl:>3} Tests  {status:<22} {detail}", **farbe)
    ohne = config.stash[_RV]["ohne_marker"]
    if ohne:
        tr.write_line(f"Tests ohne req-Marker: {len(ohne)}", red=True)
        for nodeid in ohne:
            tr.write_line(f"  {nodeid}", red=True)

    ziel = config.getoption("--rv-bericht")
    if ziel:
        pfad = Path(ziel)
        pfad.parent.mkdir(parents=True, exist_ok=True)
        md = ["# Rückverfolgbarkeitsmatrix", "",
              "Erzeugt von pytest aus den `req`-Markern und den Testergebnissen.", "",
              "| Anforderung | Tests | Status | Ergebnisse |", "|---|---|---|---|"]
        md += [f"| {r} | {a} | {s} | {d} |" for r, a, s, d in zeilen]
        rv = config.stash[_RV]["tests"]
        md += ["", "## Tests je Anforderung", ""]
        for req, *_ in zeilen:
            md.append(f"### {req}")
            md += [f"- `{n}`: {ergebnisse.get(n, 'nicht ausgeführt')}" for n in rv.get(req, [])] or ["- keiner"]
            md.append("")
        pfad.write_text("\n".join(md), encoding="utf-8")
        tr.write_line(f"Matrix geschrieben: {pfad}")
