#!/usr/bin/env bash
#
# build.sh - Script de packaging de SkyResize avec PyInstaller
#
# Ce script génère :
#   - un exécutable Linux natif (si exécuté sous Linux)
#   - un exécutable Windows .exe (via PyInstaller, nécessite soit :
#       * une exécution native sous Windows, soit
#       * une cross-compilation via Wine, si disponible sur la machine Linux)
#
# Les binaires générés sont placés dans dist/linux et dist/windows.
#
# Usage :
#   ./build.sh              -> build pour la plateforme courante
#   ./build.sh --linux      -> force le build Linux uniquement
#   ./build.sh --windows    -> force le build Windows uniquement (via Wine)
#   ./build.sh --all        -> tente les deux builds
#
set -euo pipefail

readonly COLOR_GREEN='\033[0;32m'
readonly COLOR_RED='\033[0;31m'
readonly COLOR_YELLOW='\033[1;33m'
readonly COLOR_BLUE='\033[0;34m'
readonly COLOR_RESET='\033[0m'

log_info()    { echo -e "${COLOR_BLUE}[INFO]${COLOR_RESET} $1"; }
log_success() { echo -e "${COLOR_GREEN}[OK]${COLOR_RESET} $1"; }
log_warning() { echo -e "${COLOR_YELLOW}[WARN]${COLOR_RESET} $1"; }
log_error()   { echo -e "${COLOR_RED}[ERREUR]${COLOR_RESET} $1"; }

readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly VENV_ACTIVATE="${SCRIPT_DIR}/.venv/bin/activate"
readonly APP_NAME="SkyResize"
readonly ENTRY_POINT="src/main.py"
readonly DIST_DIR="${SCRIPT_DIR}/dist"
readonly BUILD_DIR="${SCRIPT_DIR}/build"
readonly ICON_PNG="${SCRIPT_DIR}/assets/icons/icon.png"
readonly ICON_ICO="${SCRIPT_DIR}/assets/icons/icon.ico"

TARGET="auto"
case "${1:-}" in
    --linux)   TARGET="linux" ;;
    --windows) TARGET="windows" ;;
    --all)     TARGET="all" ;;
    *)         TARGET="auto" ;;
esac

# ----------------------------------------------------------------------------
# Activation de l'environnement virtuel
# ----------------------------------------------------------------------------
if [ -f "${VENV_ACTIVATE}" ]; then
    # shellcheck disable=SC1090
    source "${VENV_ACTIVATE}"
else
    log_warning "Environnement virtuel introuvable, utilisation du Python système."
fi

cd "${SCRIPT_DIR}"

if ! command -v pyinstaller &>/dev/null; then
    log_error "PyInstaller n'est pas installé. Lancez ./install.sh ou 'pip install pyinstaller'."
    exit 1
fi

mkdir -p "${DIST_DIR}/linux" "${DIST_DIR}/windows"

# ----------------------------------------------------------------------------
# Fonction : build Linux
# ----------------------------------------------------------------------------
build_linux() {
    log_info "Build de l'exécutable Linux..."

    local icon_args=()
    if [ -f "${ICON_PNG}" ]; then
        icon_args=(--icon "${ICON_PNG}")
    fi

    pyinstaller \
        --name "${APP_NAME}" \
        --onefile \
        --noconfirm \
        --distpath "${DIST_DIR}/linux" \
        --workpath "${BUILD_DIR}/linux" \
        --specpath "${BUILD_DIR}/linux" \
        --add-data "${SCRIPT_DIR}/assets:assets" \
        "${icon_args[@]}" \
        "${ENTRY_POINT}"
    log_success "Exécutable Linux généré dans ${DIST_DIR}/linux/${APP_NAME}"
}

# ----------------------------------------------------------------------------
# Fonction : build Windows (via Wine + PyInstaller, ou natif sous Windows)
# ----------------------------------------------------------------------------
build_windows() {
    log_info "Build de l'exécutable Windows (.exe)..."

    if [[ "$(uname -s)" == MINGW* || "$(uname -s)" == MSYS* || "$(uname -s)" == CYGWIN* ]]; then
        # Exécution native sous Windows
        local icon_args=()
        if [ -f "${ICON_ICO}" ]; then
            icon_args=(--icon "${ICON_ICO}")
        fi

        pyinstaller \
            --name "${APP_NAME}" \
            --onefile \
            --noconfirm \
            --windowed \
            --distpath "${DIST_DIR}/windows" \
            --workpath "${BUILD_DIR}/windows" \
            --specpath "${BUILD_DIR}/windows" \
            --add-data "${SCRIPT_DIR}/assets;assets" \
            "${icon_args[@]}" \
            "${ENTRY_POINT}"
        log_success "Exécutable Windows généré dans ${DIST_DIR}/windows/${APP_NAME}.exe"
    elif command -v wine &>/dev/null; then
        log_warning "Build croisé via Wine détecté. Ceci nécessite un Python Windows installé sous Wine."
        wine pyinstaller \
            --name "${APP_NAME}" \
            --onefile \
            --noconfirm \
            --windowed \
            --distpath "${DIST_DIR}/windows" \
            --workpath "${BUILD_DIR}/windows" \
            --specpath "${BUILD_DIR}/windows" \
            --add-data "assets;assets" \
            "${ENTRY_POINT}" || log_error "Le build Windows via Wine a échoué."
    else
        log_warning "Impossible de générer le .exe : ni environnement Windows natif, ni Wine détecté."
        log_warning "Exécutez ce script sous Windows pour générer le .exe, ou installez Wine."
    fi
}

# ----------------------------------------------------------------------------
# Exécution selon la cible demandée
# ----------------------------------------------------------------------------
case "${TARGET}" in
    linux)
        build_linux
        ;;
    windows)
        build_windows
        ;;
    all)
        build_linux
        build_windows
        ;;
    auto)
        case "$(uname -s)" in
            Linux*)  build_linux ;;
            MINGW*|MSYS*|CYGWIN*) build_windows ;;
            *) log_error "Plateforme non reconnue : $(uname -s)" ;;
        esac
        ;;
esac

echo ""
log_success "Build terminé. Résultats disponibles dans : ${DIST_DIR}"
