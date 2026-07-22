"""
settings.py — Gestion des préférences utilisateur via QSettings.

Stocke et restaure :
    - Dernière résolution personnalisée
    - Format de sortie préféré
    - Taille et position de la fenêtre
    - Dernier répertoire ouvert
    - Préférences diverses de l'interface
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from PySide6.QtCore import QSettings, QPoint, QSize

from src.config import APP_NAME, APP_ORGANIZATION


# ==============================================================================
# Clés de configuration
# ==============================================================================

class SettingsKeys:
    """Constantes pour les clés de registre / fichier de configuration."""

    WINDOW_GEOMETRY = "window/geometry"
    WINDOW_STATE = "window/state"
    WINDOW_SPLITTER = "window/splitter"

    LAST_DIRECTORY = "file/last_directory"
    LAST_INPUT_PATH = "file/last_input_path"
    LAST_OUTPUT_PATH = "file/last_output_path"

    CUSTOM_WIDTH = "resize/custom_width"
    CUSTOM_HEIGHT = "resize/custom_height"
    CUSTOM_DPI = "resize/custom_dpi"
    OUTPUT_FORMAT = "resize/output_format"

    SIDEBAR_VISIBLE = "ui/sidebar_visible"
    THEME = "ui/theme"
    LANGUAGE = "ui/language"

    UPDATE_CHECK_ENABLED = "update/check_enabled"
    LAST_UPDATE_CHECK = "update/last_check"
    SKIP_VERSION = "update/skip_version"


# ==============================================================================
# Gestionnaire de préférences
# ==============================================================================

class AppSettings:
    """
    Wrapper typé autour de QSettings pour les préférences de SkyResize.

    Utilisation :
        settings = AppSettings()
        width = settings.get_custom_width()
        settings.set_custom_width(1920)
    """

    def __init__(self) -> None:
        self._settings = QSettings(APP_ORGANIZATION, APP_NAME)

    # ------------------------------------------------------------------
    # Fenêtre
    # ------------------------------------------------------------------

    def get_window_geometry(self) -> Optional[QSize]:
        """Restaure la taille de la fenêtre."""
        value = self._settings.value(SettingsKeys.WINDOW_GEOMETRY)
        if isinstance(value, QSize):
            return value
        return None

    def set_window_geometry(self, size: QSize) -> None:
        """Sauvegarde la taille de la fenêtre."""
        self._settings.setValue(SettingsKeys.WINDOW_GEOMETRY, size)

    def get_window_state(self) -> Optional[QSize]:
        """Restaure l'état de la fenêtre."""
        value = self._settings.value(SettingsKeys.WINDOW_STATE)
        if isinstance(value, QSize):
            return value
        return None

    def set_window_state(self, state: QSize) -> None:
        """Sauvegarde l'état de la fenêtre."""
        self._settings.setValue(SettingsKeys.WINDOW_STATE, state)

    def get_splitter_sizes(self) -> list[int]:
        """Restaure les tailles du splitter."""
        value = self._settings.value(SettingsKeys.WINDOW_SPLITTER)
        if isinstance(value, list):
            return [int(v) for v in value]
        return []

    def set_splitter_sizes(self, sizes: list[int]) -> None:
        """Sauvegarde les tailles du splitter."""
        self._settings.setValue(SettingsKeys.WINDOW_SPLITTER, sizes)

    # ------------------------------------------------------------------
    # Fichier
    # ------------------------------------------------------------------

    def get_last_directory(self) -> Optional[Path]:
        """Dernier répertoire visité."""
        value = self._settings.value(SettingsKeys.LAST_DIRECTORY)
        if value and isinstance(value, str):
            p = Path(value)
            if p.exists():
                return p
        return None

    def set_last_directory(self, directory: Path) -> None:
        """Sauvegarde le dernier répertoire visité."""
        self._settings.setValue(SettingsKeys.LAST_DIRECTORY, str(directory))

    def get_last_input_path(self) -> Optional[Path]:
        """Dernier fichier d'entrée."""
        value = self._settings.value(SettingsKeys.LAST_INPUT_PATH)
        if value and isinstance(value, str):
            p = Path(value)
            if p.exists():
                return p
        return None

    def set_last_input_path(self, file_path: Path) -> None:
        """Sauvegarde le dernier fichier d'entrée."""
        self._settings.setValue(SettingsKeys.LAST_INPUT_PATH, str(file_path))

    def get_last_output_path(self) -> Optional[Path]:
        """Dernier fichier de sortie."""
        value = self._settings.value(SettingsKeys.LAST_OUTPUT_PATH)
        if value and isinstance(value, str):
            return Path(value)
        return None

    def set_last_output_path(self, file_path: Path) -> None:
        """Sauvegarde le dernier fichier de sortie."""
        self._settings.setValue(SettingsKeys.LAST_OUTPUT_PATH, str(file_path))

    # ------------------------------------------------------------------
    # Redimensionnement
    # ------------------------------------------------------------------

    def get_custom_width(self) -> int:
        """Largeur personnalisée par défaut."""
        value = self._settings.value(SettingsKeys.CUSTOM_WIDTH)
        if isinstance(value, (int, float)):
            return int(value)
        return 0

    def set_custom_width(self, width: int) -> None:
        """Sauvegarde la largeur personnalisée."""
        self._settings.setValue(SettingsKeys.CUSTOM_WIDTH, width)

    def get_custom_height(self) -> int:
        """Hauteur personnalisée par défaut."""
        value = self._settings.value(SettingsKeys.CUSTOM_HEIGHT)
        if isinstance(value, (int, float)):
            return int(value)
        return 0

    def set_custom_height(self, height: int) -> None:
        """Sauvegarde la hauteur personnalisée."""
        self._settings.setValue(SettingsKeys.CUSTOM_HEIGHT, height)

    def get_custom_dpi(self) -> int:
        """DPI par défaut."""
        from src.config import DEFAULT_DPI
        value = self._settings.value(SettingsKeys.CUSTOM_DPI)
        if isinstance(value, (int, float)):
            return int(value)
        return DEFAULT_DPI

    def set_custom_dpi(self, dpi: int) -> None:
        """Sauvegarde le DPI."""
        self._settings.setValue(SettingsKeys.CUSTOM_DPI, dpi)

    def get_output_format(self) -> str:
        """Format de sortie par défaut."""
        value = self._settings.value(SettingsKeys.OUTPUT_FORMAT)
        if isinstance(value, str):
            return value
        return "png"

    def set_output_format(self, fmt: str) -> None:
        """Sauvegarde le format de sortie."""
        self._settings.setValue(SettingsKeys.OUTPUT_FORMAT, fmt)

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------

    def get_sidebar_visible(self) -> bool:
        """Visibilité de la sidebar."""
        value = self._settings.value(SettingsKeys.SIDEBAR_VISIBLE)
        if isinstance(value, bool):
            return value
        return True

    def set_sidebar_visible(self, visible: bool) -> None:
        """Sauvegarde la visibilité de la sidebar."""
        self._settings.setValue(SettingsKeys.SIDEBAR_VISIBLE, visible)

    def get_theme(self) -> str:
        """Thème de l'interface ("dark" ou "light")."""
        value = self._settings.value(SettingsKeys.THEME)
        if isinstance(value, str) and value in ("dark", "light"):
            return value
        return "dark"

    def set_theme(self, theme: str) -> None:
        """Sauvegarde le thème de l'interface ("dark" ou "light")."""
        self._settings.setValue(SettingsKeys.THEME, theme)

    def get_language(self) -> str:
        """Langue de l'interface ("fr" ou "en")."""
        value = self._settings.value(SettingsKeys.LANGUAGE)
        if isinstance(value, str) and value in ("fr", "en"):
            return value
        return "fr"

    def set_language(self, language: str) -> None:
        """Sauvegarde la langue de l'interface ("fr" ou "en")."""
        self._settings.setValue(SettingsKeys.LANGUAGE, language)

    # ------------------------------------------------------------------
    # Mise à jour
    # ------------------------------------------------------------------

    def get_update_check_enabled(self) -> bool:
        """Vérification automatique des mises à jour activée."""
        value = self._settings.value(SettingsKeys.UPDATE_CHECK_ENABLED)
        if isinstance(value, bool):
            return value
        return True

    def set_update_check_enabled(self, enabled: bool) -> None:
        """Active/désactive la vérification auto."""
        self._settings.setValue(SettingsKeys.UPDATE_CHECK_ENABLED, enabled)

    def get_last_update_check(self) -> Optional[str]:
        """Date du dernier check de mise à jour."""
        value = self._settings.value(SettingsKeys.LAST_UPDATE_CHECK)
        if isinstance(value, str):
            return value
        return None

    def set_last_update_check(self, date_str: str) -> None:
        """Sauvegarde la date du dernier check."""
        self._settings.setValue(SettingsKeys.LAST_UPDATE_CHECK, date_str)

    def get_skip_version(self) -> str:
        """Version à ignorer (ne pas notifier l'utilisateur)."""
        value = self._settings.value(SettingsKeys.SKIP_VERSION)
        if isinstance(value, str):
            return value
        return ""

    def set_skip_version(self, version: str) -> None:
        """Ignore une version spécifique."""
        self._settings.setValue(SettingsKeys.SKIP_VERSION, version)

    # ------------------------------------------------------------------
    # Générique
    # ------------------------------------------------------------------

    def get_value(self, key: str, default: Any = None) -> Any:
        """Récupère une valeur par sa clé."""
        return self._settings.value(key, default)

    def set_value(self, key: str, value: Any) -> None:
        """Sauvegarde une valeur par sa clé."""
        self._settings.setValue(key, value)

    def sync(self) -> None:
        """Force l'écriture immédiate sur le disque."""
        self._settings.sync()

