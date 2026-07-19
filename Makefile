# ==============================================================================
# SkyResize - Makefile
# ==============================================================================
# Raccourcis pour les tâches courantes de développement.
# Usage : make <cible>
# ==============================================================================

.PHONY: help install run test test-cov lint format typecheck clean build build-linux build-windows doctor

VENV       := .venv
PYTHON     := $(VENV)/bin/python
PIP        := $(VENV)/bin/pip
PYTEST     := $(VENV)/bin/pytest

## Affiche l'aide (cible par défaut)
help:
	@echo "SkyResize - Commandes disponibles :"
	@echo ""
	@echo "  make install         Installe l'environnement et les dépendances"
	@echo "  make run             Lance l'application (GUI)"
	@echo "  make run ARGS='...'  Lance le CLI avec des arguments (ex: ARGS='version')"
	@echo "  make test            Lance la suite de tests unitaires"
	@echo "  make test-cov        Lance les tests avec rapport de couverture"
	@echo "  make lint            Vérifie le code avec flake8"
	@echo "  make format          Formate le code avec black"
	@echo "  make typecheck       Vérifie le typage avec mypy"
	@echo "  make doctor          Diagnostique l'environnement d'exécution"
	@echo "  make build           Compile l'exécutable pour la plateforme courante"
	@echo "  make build-linux     Compile l'exécutable Linux"
	@echo "  make build-windows   Compile l'exécutable Windows (.exe)"
	@echo "  make clean           Supprime les fichiers générés (build, cache...)"

## Installe l'environnement virtuel et les dépendances
install:
	./install.sh

## Lance l'application (GUI par défaut, ou CLI avec ARGS="commande ...")
run:
	./run.sh $(ARGS)

## Lance la suite de tests unitaires
test:
	$(PYTEST) tests/ -v

## Lance les tests avec rapport de couverture
test-cov:
	$(PYTEST) tests/ -v --cov=src --cov-report=term-missing --cov-report=html

## Vérifie le style du code avec flake8
lint:
	$(VENV)/bin/flake8 src/ tests/ --max-line-length=100

## Formate automatiquement le code avec black
format:
	$(VENV)/bin/black src/ tests/ --line-length=100

## Vérifie le typage statique avec mypy
typecheck:
	$(VENV)/bin/mypy src/

## Diagnostique l'environnement d'exécution (Python, ImageMagick...)
doctor:
	$(PYTHON) -m src.main doctor

## Compile l'exécutable pour la plateforme courante
build:
	./build.sh

## Compile uniquement l'exécutable Linux
build-linux:
	./build.sh --linux

## Compile uniquement l'exécutable Windows (.exe)
build-windows:
	./build.sh --windows

## Nettoie les artefacts de build, caches et fichiers temporaires
clean:
	rm -rf build/ dist/ *.egg-info .pytest_cache .mypy_cache .ruff_cache htmlcov .coverage
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@echo "Nettoyage terminé."
