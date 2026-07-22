# Makefile SkyResize-Windows
.PHONY: help install run test clean build

VENV       := .venv
PYTHON     := $(VENV)/bin/python
PIP        := $(VENV)/bin/pip

help:
	@echo "SkyResize-Windows — Commandes disponibles :"
	@echo "  make install   Crée l'environnement virtuel et installe les dépendances"
	@echo "  make run       Lance l'application (GUI)"
	@echo "  make test      Lance les tests unitaires"
	@echo "  make build     Compile l'exécutable (PyInstaller)"
	@echo "  make clean     Nettoie les artefacts de build"

install:
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

run:
	$(PYTHON) -m src.main

test:
	$(PYTHON) -m pytest tests/ -v

build:
	pyinstaller --name SkyResize --onefile --windowed --noconfirm src/main.py

clean:
	rm -rf build/ dist/ *.egg-info __pycache__ .pytest_cache
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true

