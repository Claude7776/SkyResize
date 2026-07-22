"""
config.py — Configuration centralisée et constantes de SkyResize-Windows.

Centralise toutes les valeurs fixes, chemins, formats supportés, couleurs
du thème, et paramètres de l'application. Aucune logique métier ici.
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
    "Redimensionnement d'images et de PDF — Windows"
)
APP_VERSION: Final[str] = "2.0.0"
APP_COPYRIGHT: Final[str] = f"Copyright (c) 2026 {APP_ORGANIZATION}"


# ==============================================================================
# Chemins (runtime)
# ==============================================================================

PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parent.parent

SRC_DIR: Final[Path] = PROJECT_ROOT / "src"
ASSETS_DIR: Final[Path] = PROJECT_ROOT / "assets"
ICONS_DIR: Final[Path] = ASSETS_DIR / "icons"
IMAGES_DIR: Final[Path] = ASSETS_DIR / "images"
LOGO_PATH: Final[Path] = ASSETS_DIR / "logo.ico"

LOGS_DIR: Final[Path] = PROJECT_ROOT / "logs"
LOG_FILE: Final[Path] = LOGS_DIR / "skyresize.log"
LOG_MAX_BYTES: Final[int] = 5 * 1024 * 1024  # 5 Mo
LOG_BACKUP_COUNT: Final[int] = 3

UPDATE_DIR: Final[Path] = PROJECT_ROOT / "update"
VERSION_JSON: Final[Path] = UPDATE_DIR / "version.json"


# ==============================================================================
# Résolution
# ==============================================================================

DEFAULT_DPI: Final[int] = 300
MIN_ACCEPTABLE_DPI: Final[int] = 72
MAX_DPI: Final[int] = 1200


# ==============================================================================
# Formats KDP (Amazon Kindle Direct Publishing)
# ==============================================================================
# Portage des constantes du calculateur KDP du projet racine (src/constants.py) :
# formats de trim, types de papier et fond perdu, utilisés par le mode KDP du
# panneau de conversion (voir src/kdp_calculator.py).

# Fond perdu standard KDP pour les couvertures (en pouces).
DEFAULT_BLEED_INCHES: Final[float] = 0.125

MIN_PAGE_COUNT: Final[int] = 24
MAX_PAGE_COUNT_BW: Final[int] = 828       # Livre noir & blanc, papier blanc/crème
MAX_PAGE_COUNT_COLOR: Final[int] = 590    # Livre couleur


class PaperType:
    """Identifiants des types de papier proposés par Amazon KDP."""

    WHITE: Final[str] = "white"
    CREAM: Final[str] = "cream"
    COLOR: Final[str] = "color_standard"
    COLOR_PREMIUM: Final[str] = "color_premium"


# Épaisseur d'une feuille de papier en pouces, par type de papier — valeurs
# officielles KDP utilisées pour le calcul de l'épaisseur du dos (spine).
PAPER_THICKNESS_INCHES: Final[dict[str, float]] = {
    PaperType.WHITE: 0.002252,
    PaperType.CREAM: 0.0025,
    PaperType.COLOR: 0.002252,
    PaperType.COLOR_PREMIUM: 0.002252,
}


@dataclass(frozen=True)
class TrimSize:
    """
    Représente un format de découpe (trim size) Amazon KDP.

    Attributes:
        key: Identifiant unique du format (ex: "6x9").
        width_in: Largeur en pouces.
        height_in: Hauteur en pouces.
        label: Libellé lisible pour l'interface (bilingue par nature :
            unités impériales + métriques, pas besoin de traduction).
    """

    key: str
    width_in: float
    height_in: float
    label: str


# Formats de trim les plus courants pour les livres KDP.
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

DEFAULT_TRIM_SIZE_KEY: Final[str] = "6x9"


# ==============================================================================
# Formats de fichiers supportés
# ==============================================================================

SUPPORTED_IMAGE_EXTENSIONS: Final[tuple[str, ...]] = (".png", ".jpg", ".jpeg")
SUPPORTED_PDF_EXTENSION: Final[str] = ".pdf"
SUPPORTED_INPUT_EXTENSIONS: Final[tuple[str, ...]] = (
    *SUPPORTED_IMAGE_EXTENSIONS,
    SUPPORTED_PDF_EXTENSION,
)

SUPPORTED_OUTPUT_EXTENSIONS: Final[tuple[str, ...]] = (
    ".png",
    ".jpg",
    ".jpeg",
    ".pdf",
)

# Filtre pour QFileDialog
INPUT_FILE_FILTER: Final[str] = (
    "Fichiers supportés (*.png *.jpg *.jpeg *.pdf);;"
    "Images (*.png *.jpg *.jpeg);;"
    "PDF (*.pdf)"
)

OUTPUT_FILE_FILTER: Final[str] = (
    "PNG (*.png);;"
    "JPG (*.jpg *.jpeg);;"
    "PDF (*.pdf)"
)


# ==============================================================================
# ImageMagick — Détection Windows
# ==============================================================================

WINDOWS_MAGICK_CANDIDATES: Final[tuple[str, ...]] = (
    "magick.exe",
    "convert.exe",
    "mogrify.exe",
    "identify.exe",
)

# Chemins de recherche pour magick.exe sous Windows
WINDOWS_SEARCH_PATHS: Final[tuple[str, ...]] = (
    # Program Files standard 64-bit
    r"C:\Program Files\ImageMagick",
    r"C:\Program Files\ImageMagick-7.1.0-Q16-HDRI",
    r"C:\Program Files\ImageMagick-7.1.1-Q16-HDRI",
    r"C:\Program Files\ImageMagick-7.0.10-Q16-HDRI",
    r"C:\Program Files\ImageMagick-7.0.11-Q16-HDRI",
    r"C:\Program Files\ImageMagick-6.9.12-Q16",
    r"C:\Program Files\ImageMagick-6.9.11-Q16",
    # Program Files (x86) 32-bit
    r"C:\Program Files (x86)\ImageMagick",
    r"C:\Program Files (x86)\ImageMagick-7.1.0-Q16-HDRI",
    r"C:\Program Files (x86)\ImageMagick-7.1.1-Q16-HDRI",
    r"C:\Program Files (x86)\ImageMagick-7.0.10-Q16-HDRI",
    r"C:\Program Files (x86)\ImageMagick-7.0.11-Q16-HDRI",
    r"C:\Program Files (x86)\ImageMagick-6.9.12-Q16",
    r"C:\Program Files (x86)\ImageMagick-6.9.11-Q16",
    # Chemin GitHub Actions / local
    r"C:\tools\ImageMagick",
)

# URL de téléchargement ImageMagick pour Windows
IMAGEMAGICK_DOWNLOAD_URL: Final[str] = (
    "https://imagemagick.org/script/download.php#windows"
)
IMAGEMAGICK_DIRECT_DOWNLOAD: Final[str] = (
    "https://github.com/ImageMagick/ImageMagick/releases/download/7.1.2-27/ImageMagick-7.1.2-27-Q16-HDRI-x64-dll.exe"
)

# Timeout par défaut pour les commandes ImageMagick (secondes)
IMAGEMAGICK_TIMEOUT: Final[int] = 300


# ==============================================================================
# Interface graphique — Dimensions
# ==============================================================================

WINDOW_MIN_WIDTH: Final[int] = 1000
WINDOW_MIN_HEIGHT: Final[int] = 680
WINDOW_DEFAULT_WIDTH: Final[int] = 1200
WINDOW_DEFAULT_HEIGHT: Final[int] = 760

SIDEBAR_WIDTH: Final[int] = 220
LOG_HEIGHT: Final[int] = 180
PREVIEW_MIN_HEIGHT: Final[int] = 300


# ==============================================================================
# Thème sombre (palette complète)
# ==============================================================================

@dataclass(frozen=True)
class DarkTheme:
    """Palette de couleurs complète du thème sombre SkyResize-Windows."""

    # Arrière-plans
    background: str = "#1a1b2e"       # Fond principal très sombre
    surface: str = "#232540"          # Surface / cartes
    surface_alt: str = "#2a2d4a"      # Surface alternative (sidebar)
    surface_hover: str = "#323560"    # Hover sur les surfaces

    # Primaire / Accent
    primary: str = "#6c8cff"          # Bleu primaire (boutons, liens)
    primary_hover: str = "#5a7af5"    # Hover primaire
    primary_active: str = "#4a6ae5"   # Active / Pressed

    # Accents
    accent: str = "#7cde97"           # Vert accent (succès, progression)
    accent_warning: str = "#f5b342"   # Jaune / Orange (avertissements)
    accent_danger: str = "#e5534b"    # Rouge (erreurs, arrêt)

    # Texte
    text_primary: str = "#e2e4f0"     # Texte principal
    text_secondary: str = "#9094b8"   # Texte secondaire
    text_muted: str = "#5c6080"       # Texte désactivé / muted
    text_on_primary: str = "#ffffff"  # Texte sur fond primaire

    # Bordures
    border: str = "#3a3d5c"           # Bordure standard
    border_light: str = "#454870"     # Bordure légère
    border_focus: str = "#6c8cff"     # Bordure de focus

    # Zones spéciales
    dropzone_bg: str = "#1e2040"      # Fond zone de drop
    dropzone_border: str = "#4a4d7a"  # Bordure zone de drop
    dropzone_hover: str = "#2a2d60"   # Hover zone de drop
    log_bg: str = "#0d0e1a"           # Fond zone de logs
    progress_bg: str = "#232540"      # Fond barre de progression


DARK_THEME: Final[DarkTheme] = DarkTheme()


# ==============================================================================
# Thème clair (mêmes teintes primaires/accent que le thème sombre, inversé)
# ==============================================================================

LIGHT_THEME: Final[DarkTheme] = DarkTheme(
    # Arrière-plans
    background="#f4f5fb",
    surface="#ffffff",
    surface_alt="#eceefa",
    surface_hover="#e2e5f6",
    # Primaire / Accent (identiques au thème sombre)
    primary="#6c8cff",
    primary_hover="#5a7af5",
    primary_active="#4a6ae5",
    # Accents (assombris pour rester lisibles sur fond clair)
    accent="#2f9e5c",
    accent_warning="#c9821a",
    accent_danger="#d33d34",
    # Texte
    text_primary="#1c1e2e",
    text_secondary="#585c7a",
    text_muted="#9497b3",
    text_on_primary="#ffffff",
    # Bordures
    border="#d8dae8",
    border_light="#e6e8f2",
    border_focus="#6c8cff",
    # Zones spéciales
    dropzone_bg="#eef0fb",
    dropzone_border="#c3c8e8",
    dropzone_hover="#e2e6fa",
    log_bg="#ffffff",
    progress_bg="#e4e7f5",
)


_THEMES_BY_NAME: Final[dict[str, DarkTheme]] = {
    "dark": DARK_THEME,
    "light": LIGHT_THEME,
}


def get_theme_by_name(name: str) -> DarkTheme:
    """
    Résout un thème à partir de son nom ("dark"/"light").

    Args:
        name: Nom du thème. Toute valeur inconnue retombe sur DARK_THEME.

    Returns:
        DarkTheme: instance de thème correspondante.
    """
    return _THEMES_BY_NAME.get(name, DARK_THEME)


# ==============================================================================
# Construction de la feuille de style QSS
# ==============================================================================

def build_stylesheet(theme: DarkTheme | None = None) -> str:
    """
    Génère la feuille de style Qt (QSS) complète à partir de la palette.

    Args:
        theme: Palette à utiliser (DARK_THEME par défaut).

    Returns:
        str: Feuille de style QSS complète.
    """
    t = theme or DARK_THEME
    return f"""
        QMainWindow, QWidget {{
            background-color: {t.background};
            color: {t.text_primary};
            font-family: 'Segoe UI Variable', 'Segoe UI', 'Cantarell', sans-serif;
            font-size: 13px;
        }}

        QWidget#sidebar {{
            background-color: {t.surface_alt};
            border-right: 1px solid {t.border};
        }}

        QWidget#content {{
            background-color: {t.background};
        }}

        QFrame#dropZone {{
            background-color: {t.dropzone_bg};
            border: 2px dashed {t.dropzone_border};
            border-radius: 12px;
        }}
        QFrame#dropZone:hover {{
            background-color: {t.dropzone_hover};
            border-color: {t.primary};
        }}
        QFrame#dropZone[dragOver="true"] {{
            background-color: {t.dropzone_hover};
            border-color: {t.accent};
        }}
        QLabel#dropLabel {{
            color: {t.text_secondary};
            font-size: 15px;
        }}

        QLabel#previewLabel {{
            background-color: {t.surface};
            border: 1px solid {t.border};
            border-radius: 8px;
        }}
        QLabel#sectionTitle {{
            color: {t.text_secondary};
            font-weight: 600;
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 1px;
            padding-top: 4px;
        }}
        QLabel#fileInfoLabel {{
            color: {t.text_secondary};
            font-size: 12px;
            padding: 4px;
        }}
        QLabel#versionLabel {{
            color: {t.text_muted};
            font-size: 11px;
        }}

        QPushButton {{
            background-color: {t.surface};
            color: {t.text_primary};
            border: 1px solid {t.border};
            border-radius: 6px;
            padding: 8px 18px;
            min-height: 20px;
        }}
        QPushButton:hover {{
            background-color: {t.surface_hover};
            border-color: {t.border_light};
        }}
        QPushButton:pressed {{
            background-color: {t.primary_active};
        }}
        QPushButton:disabled {{
            background-color: {t.surface};
            color: {t.text_muted};
            border-color: {t.border};
        }}
        QPushButton#primaryButton {{
            background-color: {t.primary};
            color: {t.text_on_primary};
            font-weight: 600;
            border: none;
            padding: 10px 24px;
        }}
        QPushButton#primaryButton:hover {{
            background-color: {t.primary_hover};
        }}
        QPushButton#primaryButton:disabled {{
            background-color: {t.border};
            color: {t.text_muted};
        }}
        QPushButton#sidebarButton {{
            background-color: transparent;
            border: none;
            border-radius: 6px;
            text-align: left;
            padding: 8px 14px;
            font-size: 13px;
        }}
        QPushButton#sidebarButton:hover {{
            background-color: {t.surface_hover};
        }}
        QPushButton#sidebarButton:checked {{
            background-color: {t.primary};
            color: {t.text_on_primary};
        }}
        QPushButton#convertButton {{
            background-color: {t.primary};
            color: {t.text_on_primary};
            font-weight: 600;
            font-size: 14px;
            border: none;
            padding: 12px 28px;
            border-radius: 8px;
        }}
        QPushButton#convertButton:hover {{
            background-color: {t.primary_hover};
        }}
        QPushButton#convertButton:disabled {{
            background-color: {t.border};
            color: {t.text_muted};
        }}

        QWidget#onboardingCard {{
            background-color: {t.surface};
            border: 1px solid {t.border};
            border-radius: 12px;
        }}
        QPushButton#onboardingDot {{
            background-color: {t.border_light};
            border: none;
            border-radius: 4px;
            min-width: 8px;
            max-width: 8px;
            min-height: 8px;
            max-height: 8px;
        }}
        QPushButton#onboardingDot:hover {{
            background-color: {t.text_secondary};
        }}
        QPushButton#onboardingDot:checked {{
            background-color: {t.primary};
            min-width: 20px;
            max-width: 20px;
        }}

        QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
            background-color: {t.surface};
            border: 1px solid {t.border};
            border-radius: 6px;
            padding: 6px 10px;
            color: {t.text_primary};
            min-height: 20px;
        }}
        QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{
            border-color: {t.border_focus};
        }}
        QComboBox::drop-down {{
            border: none;
            padding-right: 8px;
        }}
        QComboBox QAbstractItemView {{
            background-color: {t.surface};
            border: 1px solid {t.border};
            selection-background-color: {t.primary};
            color: {t.text_primary};
        }}

        QCheckBox, QRadioButton {{
            spacing: 8px;
            color: {t.text_primary};
        }}
        QCheckBox::indicator, QRadioButton::indicator {{
            width: 18px;
            height: 18px;
        }}

        QProgressBar {{
            background-color: {t.progress_bg};
            border: 1px solid {t.border};
            border-radius: 6px;
            text-align: center;
            color: {t.text_primary};
            font-size: 12px;
            min-height: 22px;
        }}
        QProgressBar::chunk {{
            background-color: {t.accent};
            border-radius: 5px;
        }}

        QTextEdit, QPlainTextEdit {{
            background-color: {t.log_bg};
            color: {t.text_secondary};
            border: 1px solid {t.border};
            border-radius: 6px;
            font-family: 'Cascadia Code', 'Fira Code', 'Consolas', monospace;
            font-size: 12px;
        }}

        QScrollBar:vertical {{
            background: {t.background};
            width: 10px;
            border-radius: 5px;
        }}
        QScrollBar::handle:vertical {{
            background: {t.border};
            border-radius: 5px;
            min-height: 30px;
        }}
        QScrollBar::handle:vertical:hover {{
            background: {t.border_light};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0px;
        }}

        QGroupBox {{
            border: 1px solid {t.border};
            border-radius: 8px;
            margin-top: 12px;
            padding: 16px 12px 12px 12px;
            font-weight: 600;
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            subcontrol-position: top left;
            padding: 4px 10px;
            color: {t.text_secondary};
        }}

        QTabWidget::pane {{
            border: 1px solid {t.border};
            border-radius: 6px;
            background-color: {t.background};
        }}
        QTabBar::tab {{
            background-color: {t.surface};
            color: {t.text_secondary};
            border: 1px solid {t.border};
            padding: 8px 16px;
            margin-right: 2px;
        }}
        QTabBar::tab:selected {{
            background-color: {t.background};
            color: {t.text_primary};
            border-bottom-color: {t.primary};
        }}

        QToolTip {{
            background-color: {t.surface_alt};
            color: {t.text_primary};
            border: 1px solid {t.border};
            border-radius: 4px;
            padding: 4px 8px;
        }}

        QStatusBar {{
            background-color: {t.surface};
            color: {t.text_secondary};
            border-top: 1px solid {t.border};
            font-size: 12px;
        }}
        QStatusBar::item {{
            border: none;
        }}

        QSplitter::handle {{
            background-color: {t.border};
            width: 1px;
        }}
    """

