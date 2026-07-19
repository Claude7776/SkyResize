#!/usr/bin/env bash
#
# install.sh - Script d'installation de SkyResize
#
# Ce script :
#   1. Crée un environnement virtuel Python (.venv)
#   2. Active l'environnement virtuel
#   3. Met à jour pip
#   4. Installe les dépendances Python (requirements.txt)
#   5. Vérifie la présence d'ImageMagick sur le système
#   6. Affiche la version d'ImageMagick détectée
#   7. Affiche un message de succès final
#
# Usage :
#   ./install.sh
#
set -euo pipefail

# ----------------------------------------------------------------------------
# Couleurs pour l'affichage terminal
# ----------------------------------------------------------------------------
readonly COLOR_GREEN='\033[0;32m'
readonly COLOR_RED='\033[0;31m'
readonly COLOR_YELLOW='\033[1;33m'
readonly COLOR_BLUE='\033[0;34m'
readonly COLOR_RESET='\033[0m'

log_info()    { echo -e "${COLOR_BLUE}[INFO]${COLOR_RESET} $1"; }
log_success() { echo -e "${COLOR_GREEN}[OK]${COLOR_RESET} $1"; }
log_warning() { echo -e "${COLOR_YELLOW}[WARN]${COLOR_RESET} $1"; }
log_error()   { echo -e "${COLOR_RED}[ERREUR]${COLOR_RESET} $1"; }

# ----------------------------------------------------------------------------
# Variables
# ----------------------------------------------------------------------------
readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly VENV_DIR="${SCRIPT_DIR}/.venv"
readonly REQUIREMENTS_FILE="${SCRIPT_DIR}/requirements.txt"
readonly PYTHON_BIN="${PYTHON_BIN:-python3}"

# ----------------------------------------------------------------------------
# 1. Vérification de la présence de Python 3
# ----------------------------------------------------------------------------
log_info "Vérification de la présence de Python 3..."
if ! command -v "${PYTHON_BIN}" &>/dev/null; then
    log_error "Python 3 est introuvable. Merci de l'installer avant de continuer."
    exit 1
fi
PYTHON_VERSION="$(${PYTHON_BIN} --version 2>&1)"
log_success "Python détecté : ${PYTHON_VERSION}"

# ----------------------------------------------------------------------------
# 2. Création de l'environnement virtuel
# ----------------------------------------------------------------------------
if [ -d "${VENV_DIR}" ]; then
    log_warning "L'environnement virtuel existe déjà (${VENV_DIR}). Étape ignorée."
else
    log_info "Création de l'environnement virtuel dans ${VENV_DIR}..."
    "${PYTHON_BIN}" -m venv "${VENV_DIR}"
    log_success "Environnement virtuel créé."
fi

# ----------------------------------------------------------------------------
# 3. Activation de l'environnement virtuel
# ----------------------------------------------------------------------------
log_info "Activation de l'environnement virtuel..."
# shellcheck disable=SC1091
source "${VENV_DIR}/bin/activate"
log_success "Environnement virtuel activé."

# ----------------------------------------------------------------------------
# 4. Mise à jour de pip
# ----------------------------------------------------------------------------
log_info "Mise à jour de pip..."
pip install --upgrade pip --quiet
log_success "pip mis à jour."

# ----------------------------------------------------------------------------
# 5. Installation des dépendances Python
# ----------------------------------------------------------------------------
if [ -f "${REQUIREMENTS_FILE}" ]; then
    log_info "Installation des dépendances Python depuis requirements.txt..."
    pip install -r "${REQUIREMENTS_FILE}"
    log_success "Dépendances Python installées."
else
    log_error "Fichier requirements.txt introuvable dans ${SCRIPT_DIR}."
    exit 1
fi

# ----------------------------------------------------------------------------
# 6. Vérification de la présence d'ImageMagick
# ----------------------------------------------------------------------------
log_info "Vérification de la présence d'ImageMagick..."

IMAGEMAGICK_BIN=""
if command -v magick &>/dev/null; then
    IMAGEMAGICK_BIN="magick"
elif command -v convert &>/dev/null; then
    IMAGEMAGICK_BIN="convert"
fi

if [ -z "${IMAGEMAGICK_BIN}" ]; then
    log_error "ImageMagick n'est pas installé sur ce système."
    echo ""
    echo "  Pour l'installer :"
    echo "    - Debian/Ubuntu : sudo apt-get install imagemagick"
    echo "    - Fedora        : sudo dnf install ImageMagick"
    echo "    - Arch Linux    : sudo pacman -S imagemagick"
    echo "    - macOS (brew)  : brew install imagemagick"
    echo "    - Windows       : https://imagemagick.org/script/download.php#windows"
    echo ""
    exit 1
fi

IMAGEMAGICK_VERSION="$(${IMAGEMAGICK_BIN} -version | head -n 1)"
log_success "ImageMagick détecté : ${IMAGEMAGICK_VERSION}"

# ----------------------------------------------------------------------------
# 6bis. Vérification de la présence de Ghostscript (requis pour les PDF)
# ----------------------------------------------------------------------------
log_info "Vérification de la présence de Ghostscript (traitement des PDF)..."

if command -v gs &>/dev/null; then
    GS_VERSION="$(gs --version)"
    log_success "Ghostscript détecté : version ${GS_VERSION}"
else
    log_warning "Ghostscript est introuvable. Il est requis par ImageMagick pour"
    log_warning "lire/convertir les fichiers PDF (redimensionnement, PDF -> PNG...)."
    echo ""
    echo "  Pour l'installer :"
    echo "    - Debian/Ubuntu : sudo apt-get install ghostscript"
    echo "    - Fedora        : sudo dnf install ghostscript"
    echo "    - Arch Linux    : sudo pacman -S ghostscript"
    echo "    - macOS (brew)  : brew install ghostscript"
    echo "    - Windows       : https://ghostscript.com/releases/gsdnld.html"
    echo ""
fi

# ----------------------------------------------------------------------------
# 7. Message de succès final
# ----------------------------------------------------------------------------
echo ""
echo -e "${COLOR_GREEN}=============================================${COLOR_RESET}"
echo -e "${COLOR_GREEN}  SkyResize a été installé avec succès ! 🎉${COLOR_RESET}"
echo -e "${COLOR_GREEN}=============================================${COLOR_RESET}"
echo ""
echo "  Pour lancer l'application :"
echo "    ./run.sh"
echo ""
echo "  Pour utiliser le CLI directement :"
echo "    source .venv/bin/activate"
echo "    python -m src.main --help"
echo ""
