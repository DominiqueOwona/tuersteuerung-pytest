"""Wurzel-conftest: Kommandozeilenoptionen müssen hier stehen, damit pytest sie immer kennt."""


def pytest_addoption(parser):
    parser.addoption("--rv-bericht", default=None, metavar="DATEI",
                     help="Rückverfolgbarkeitsmatrix zusätzlich als Markdown in DATEI schreiben")
