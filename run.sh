#!/usr/bin/env bash
#
# run.sh - Script de lancement de SkyResize
#
# Ce script :
#   1. Active l'environnement virtuel (.venv)
#   2. Lance l'application SkyResize
#      - Sans argument : lance l'interface graphique (GUI)
#      - Avec arguments : transmet les arguments au CLI (ex: ./run.sh resize ...)
#
# Usage :
#   ./run.sh                     -> lance la GUI
#   ./run.sh resize --help       -> lance le CLI avec la commande "resize"
#   ./run.sh version             -> affiche la version
#
set -euo pipefail

readonly COLOR_RED='\033[0;31m'
readonly COLOR_BLUE='\033[0;34m'
readonly COLOR_RESET='\033[0m'

log_info()  { echo -e "${COLOR_BLUE}[INFO]${COLOR_RESET} $1"; }
log_error() { echo -e "${COLOR_RED}[ERREUR]${COLOR_RESET} $1"; }

readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly VENV_DIR="${SCRIPT_DIR}/.venv"
readonly VENV_ACTIVATE="${VENV_DIR}/bin/activate"

# ----------------------------------------------------------------------------
# Vérification de l'environnement virtuel
# ----------------------------------------------------------------------------
if [ ! -f "${VENV_ACTIVATE}" ]; then
    log_error "Environnement virtuel introuvable."
    log_error "Merci d'exécuter ./install.sh avant de lancer l'application."
    exit 1
fi

# shellcheck disable=SC1090
source "${VENV_ACTIVATE}"

cd "${SCRIPT_DIR}"

# ----------------------------------------------------------------------------
# Lancement de l'application
# ----------------------------------------------------------------------------
if [ "$#" -eq 0 ]; then
    log_info "Lancement de SkyResize (interface graphique)..."
    python -m src.main --gui
else
    log_info "Lancement de SkyResize CLI avec les arguments : $*"
    python -m src.main "$@"
fi
