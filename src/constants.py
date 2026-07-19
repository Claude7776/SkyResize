"""
constants.py
============

Constantes globales de l'application SkyResize.

Ce module centralise toutes les valeurs fixes utilisées par le reste de
l'application : résolutions, formats de trim (découpe) Amazon KDP, types
de papier, marges de sécurité, formats de fichiers supportés, etc.

Aucune logique métier ne doit se trouver dans ce fichier : uniquement des
constantes et des structures de données statiques (dataclasses "frozen").
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Final


# ==============================================================================
# Métadonnées de l'application
# ==============================================================================

APP_NAME: Final[str] = "SkyResize"
APP_ORGANIZATION: Final[str] = "SkyResize Project"
APP_DESCRIPTION: Final[str] = (
    "Redimensionnement automatique d'images et de PDF aux formats Amazon KDP"
)


# ==============================================================================
# Chemins par défaut
# ==============================================================================

# Racine du projet (dossier contenant src/, assets/, exports/, etc.)
PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parent.parent

ASSETS_DIR: Final[Path] = PROJECT_ROOT / "assets"
ICONS_DIR: Final[Path] = ASSETS_DIR / "icons"
FONTS_DIR: Final[Path] = ASSETS_DIR / "fonts"
IMAGES_DIR: Final[Path] = ASSETS_DIR / "images"

EXPORTS_DIR: Final[Path] = PROJECT_ROOT / "exports"
LOGS_DIR: Final[Path] = PROJECT_ROOT / "logs"
LOG_FILE: Final[Path] = LOGS_DIR / "skyresize.log"


# ==============================================================================
# Résolution et unités
# ==============================================================================

# Résolution standard recommandée par Amazon KDP pour l'impression.
DEFAULT_DPI: Final[int] = 300

# Résolution minimale acceptée par KDP en dessous de laquelle un avertissement
# de qualité doit être levé.
MIN_ACCEPTABLE_DPI: Final[int] = 150

# Facteurs de conversion d'unités.
INCH_TO_MM: Final[float] = 25.4
MM_TO_INCH: Final[float] = 1 / INCH_TO_MM


# ==============================================================================
# Marges et fond perdu (bleed)
# ==============================================================================

# Fond perdu standard KDP pour les couvertures avec bleed (en pouces).
DEFAULT_BLEED_INCHES: Final[float] = 0.125

# Marge de sécurité intérieure minimale recommandée (en pouces).
DEFAULT_SAFETY_MARGIN_INCHES: Final[float] = 0.25

# Marge supplémentaire ajoutée côté reliure (gouttière) selon le nombre de
# pages, en pouces. Clé = nombre de pages minimum, valeur = marge gouttière.
GUTTER_MARGIN_TABLE: Final[dict[int, float]] = {
    24: 0.375,
    150: 0.5,
    300: 0.625,
    500: 0.75,
    700: 0.875,
}


# ==============================================================================
# Types de papier KDP et épaisseur (pour le calcul du dos / spine)
# ==============================================================================

class PaperType:
    """Identifiants des types de papier proposés par Amazon KDP."""

    WHITE: Final[str] = "white"
    CREAM: Final[str] = "cream"
    COLOR: Final[str] = "color_standard"
    COLOR_PREMIUM: Final[str] = "color_premium"


# Épaisseur d'une feuille de papier en pouces, par type de papier.
# Ces valeurs correspondent aux specs officielles Amazon KDP pour le calcul
# de l'épaisseur du dos (spine width).
PAPER_THICKNESS_INCHES: Final[dict[str, float]] = {
    PaperType.WHITE: 0.002252,
    PaperType.CREAM: 0.0025,
    PaperType.COLOR: 0.002252,
    PaperType.COLOR_PREMIUM: 0.002252,
}


# ==============================================================================
# Formats de trim (découpe) KDP disponibles
# ==============================================================================

@dataclass(frozen=True)
class TrimSize:
    """
    Représente un format de découpe (trim size) Amazon KDP.

    Attributes:
        key: Identifiant unique du format (ex: "6x9").
        width_in: Largeur en pouces.
        height_in: Hauteur en pouces.
        label: Libellé lisible pour l'interface utilisateur.
    """

    key: str
    width_in: float
    height_in: float
    label: str


# Liste des formats de trim les plus courants pour les livres KDP
# (Kindle Direct Publishing - Impression à la demande).
KDP_TRIM_SIZES: Final[dict[str, TrimSize]] = {
    "5x8": TrimSize("5x8", 5.0, 8.0, "5\" x 8\" (12.7 x 20.32 cm)"),
    "5.06x7.81": TrimSize("5.06x7.81", 5.06, 7.81, "5.06\" x 7.81\" (12.85 x 19.84 cm)"),
    "5.25x8": TrimSize("5.25x8", 5.25, 8.0, "5.25\" x 8\" (13.34 x 20.32 cm)"),
    "5.5x8.5": TrimSize("5.5x8.5", 5.5, 8.5, "5.5\" x 8.5\" (13.97 x 21.59 cm)"),
    "6x9": TrimSize("6x9", 6.0, 9.0, "6\" x 9\" (15.24 x 22.86 cm)"),
    "6.14x9.21": TrimSize("6.14x9.21", 6.14, 9.21, "6.14\" x 9.21\" (15.6 x 23.39 cm)"),
    "6.69x9.61": TrimSize("6.69x9.61", 6.69, 9.61, "6.69\" x 9.61\" (17 x 24.41 cm)"),
    "7x10": TrimSize("7x10", 7.0, 10.0, "7\" x 10\" (17.78 x 25.4 cm)"),
    "7.44x9.69": TrimSize("7.44x9.69", 7.44, 9.69, "7.44\" x 9.69\" (18.9 x 24.61 cm)"),
    "7.5x9.25": TrimSize("7.5x9.25", 7.5, 9.25, "7.5\" x 9.25\" (19.05 x 23.5 cm)"),
    "8x10": TrimSize("8x10", 8.0, 10.0, "8\" x 10\" (20.32 x 25.4 cm)"),
    "8.25x6": TrimSize("8.25x6", 8.25, 6.0, "8.25\" x 6\" (20.96 x 15.24 cm)"),
    "8.25x8.25": TrimSize("8.25x8.25", 8.25, 8.25, "8.25\" x 8.25\" (20.96 x 20.96 cm)"),
    "8.5x8.5": TrimSize("8.5x8.5", 8.5, 8.5, "8.5\" x 8.5\" (21.59 x 21.59 cm)"),
    "8.5x11": TrimSize("8.5x11", 8.5, 11.0, "8.5\" x 11\" (21.59 x 27.94 cm)"),
    "8.27x11.69": TrimSize("8.27x11.69", 8.27, 11.69, "A4 - 8.27\" x 11.69\" (21 x 29.7 cm)"),
}

# Format de trim par défaut si aucun n'est spécifié par l'utilisateur.
DEFAULT_TRIM_SIZE_KEY: Final[str] = "6x9"


# ==============================================================================
# Bornes du nombre de pages (contraintes KDP)
# ==============================================================================

MIN_PAGE_COUNT: Final[int] = 24
MAX_PAGE_COUNT_BW: Final[int] = 828       # Livre noir & blanc, papier blanc/crème
MAX_PAGE_COUNT_COLOR: Final[int] = 590    # Livre couleur


# ==============================================================================
# Formats de fichiers supportés
# ==============================================================================

SUPPORTED_IMAGE_EXTENSIONS: Final[tuple[str, ...]] = (".png", ".jpg", ".jpeg")
SUPPORTED_PDF_EXTENSION: Final[str] = ".pdf"
SUPPORTED_INPUT_EXTENSIONS: Final[tuple[str, ...]] = (
    *SUPPORTED_IMAGE_EXTENSIONS,
    SUPPORTED_PDF_EXTENSION,
)


# ==============================================================================
# Paramètres ImageMagick
# ==============================================================================

# Noms de binaires possibles selon la plateforme / version d'ImageMagick.
IMAGEMAGICK_BINARY_CANDIDATES: Final[tuple[str, ...]] = ("magick", "convert")

# Timeout par défaut (en secondes) pour les appels subprocess ImageMagick.
IMAGEMAGICK_DEFAULT_TIMEOUT: Final[int] = 120


# ==============================================================================
# Interface graphique
# ==============================================================================

@dataclass(frozen=True)
class DarkTheme:
    """Palette de couleurs du thème sombre de l'interface PySide6."""

    background: str = "#1e1e2e"
    surface: str = "#282a3a"
    surface_alt: str = "#313244"
    primary: str = "#89b4fa"
    primary_hover: str = "#74a3f5"
    accent: str = "#a6e3a1"
    danger: str = "#f38ba8"
    warning: str = "#f9e2af"
    text_primary: str = "#cdd6f4"
    text_secondary: str = "#9399b2"
    border: str = "#45475a"


DARK_THEME: Final[DarkTheme] = DarkTheme()

DEFAULT_WINDOW_WIDTH: Final[int] = 1100
DEFAULT_WINDOW_HEIGHT: Final[int] = 720
