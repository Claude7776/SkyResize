"""
detector.py — Détection automatique du binaire ImageMagick sur Windows.

Parcourt :
    1. Les variables d'environnement PATH
    2. Program Files et Program Files (x86)
    3. Les candidats dans la configuration

Fournit une API pour vérifier la présence et obtenir le chemin.
"""

from __future__ import annotations

import os
import platform
from pathlib import Path
from typing import Optional

from src.config import (
    APP_NAME,
    IMAGEMAGICK_DIRECT_DOWNLOAD,
    IMAGEMAGICK_DOWNLOAD_URL,
    IMAGEMAGICK_TIMEOUT,
    WINDOWS_MAGICK_CANDIDATES,
    WINDOWS_SEARCH_PATHS,
)
from src.logger import get_logger

logger = get_logger(__name__)


# ==============================================================================
# Exceptions
# ==============================================================================

class ImageMagickNotFoundError(Exception):
    """Levée lorsque magick.exe n'est pas trouvé sur le système."""

    def __init__(self, message: Optional[str] = None) -> None:
        super().__init__(
            message
            or f"{APP_NAME} n'a pas trouvé ImageMagick sur ce système.\n"
            f"Téléchargez-le depuis : {IMAGEMAGICK_DOWNLOAD_URL}"
        )


# ==============================================================================
# Détecteur
# ==============================================================================

class ImageMagickDetector:
    """
    Détecte et localise le binaire ImageMagick (magick.exe) sur Windows.

    Stratégie de recherche :
        1. `where magick.exe` ou `which magick.exe` via PATH
        2. Chemins connus dans Program Files / Program Files (x86)
        3. Chemins additionnels dans WINDOWS_SEARCH_PATHS
    """

    def __init__(self) -> None:
        self._binary_path: Optional[Path] = None
        self._version: Optional[str] = None
        self._detected: bool = False

    # ------------------------------------------------------------------
    # Détection
    # ------------------------------------------------------------------

    def detect(self, force: bool = False) -> bool:
        """
        Lance la détection du binaire ImageMagick.

        Args:
            force: Si True, force une re-détection même si déjà faite.

        Returns:
            bool: True si un binaire valide a été trouvé.
        """
        if self._detected and not force:
            return True

        candidates = self._find_candidates()
        for candidate in candidates:
            if self._validate_binary(candidate):
                self._binary_path = candidate
                self._detected = True
                logger.info(f"ImageMagick détecté : {candidate}")
                return True

        self._detected = False
        self._binary_path = None
        logger.warning("ImageMagick non détecté sur ce système")
        return False

    @staticmethod
    def _candidate_names() -> tuple[str, ...]:
        """
        Noms de binaires à rechercher, adaptés à la plateforme.

        SkyResize-Windows cible Windows (distribué via l'installateur
        Inno Setup), donc WINDOWS_MAGICK_CANDIDATES (suffixe .exe) reste la
        référence. Sur une autre plateforme (dev/test hors Windows), on
        cherche en plus "magick" (sans .exe) pour que `make run` fonctionne
        pendant le développement local avant packaging Windows.

        Important : ImageMagickWrapper construit toujours ses commandes en
        style "outil unifié" (ex: [binaire, "identify", ...],
        [binaire, "convert", ...]), comme le fait `magick`/`magick.exe`
        (ImageMagick 7+). On ne doit donc PAS ajouter les noms d'outils
        historiques séparés d'ImageMagick 6 (convert/identify/mogrify sans
        .exe) : ce sont des binaires autonomes, pas des sous-commandes, et
        les traiter comme le dispatcher unifié casse toutes les commandes
        (ex: "convert identify fichier.png" est invalide).
        """
        if platform.system() == "Windows":
            return WINDOWS_MAGICK_CANDIDATES
        return WINDOWS_MAGICK_CANDIDATES + ("magick",)

    def _find_candidates(self) -> list[Path]:
        """
        Rassemble tous les chemins candidats possibles.

        Returns:
            list[Path]: Liste ordonnée des candidats (du plus probable au
                moins probable).
        """
        candidates: list[Path] = []
        candidate_names = self._candidate_names()

        # 1. Recherche dans PATH
        for binary_name in candidate_names:
            found = self._search_path(binary_name)
            candidates.extend(found)

        # 2. Recherche dans Program Files / chemins connus (Windows uniquement)
        for search_path in WINDOWS_SEARCH_PATHS:
            base = Path(search_path)
            if base.exists():
                for binary_name in candidate_names:
                    candidate = base / binary_name
                    candidates.append(candidate)

        # 3. Variable d'environnement MAGICK_HOME
        magick_home = os.environ.get("MAGICK_HOME")
        if magick_home:
            magick_path = Path(magick_home)
            for binary_name in candidate_names:
                candidate = magick_path / binary_name
                candidates.append(candidate)
                candidate_exe = magick_path / "bin" / binary_name
                candidates.append(candidate_exe)

        return candidates

    @staticmethod
    def _search_path(binary_name: str) -> list[Path]:
        """
        Cherche un binaire dans les répertoires du PATH.

        Args:
            binary_name: Nom du binaire (ex: "magick.exe").

        Returns:
            list[Path]: Chemins trouvés.
        """
        found: list[Path] = []
        path_dirs = os.environ.get("PATH", "").split(os.pathsep)

        for directory in path_dirs:
            dir_path = Path(directory.strip())
            if not dir_path.exists():
                continue
            candidate = dir_path / binary_name
            if candidate.exists():
                found.append(candidate.resolve())

        return found

    def _validate_binary(self, binary_path: Path) -> bool:
        """
        Vérifie qu'un candidat est un exécutable ImageMagick valide.

        Args:
            binary_path: Chemin du binaire à valider.

        Returns:
            bool: True si le binaire répond correctement.
        """
        if not binary_path.exists():
            return False

        try:
            import subprocess
            result = subprocess.run(
                [str(binary_path), "-version"],
                capture_output=True,
                text=True,
                timeout=IMAGEMAGICK_TIMEOUT,
            )
            if result.returncode == 0:
                first_line = result.stdout.splitlines()[0] if result.stdout else ""
                self._version = first_line.strip()
                return True
        except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
            pass

        return False

    # ------------------------------------------------------------------
    # Propriétés
    # ------------------------------------------------------------------

    @property
    def binary_path(self) -> Optional[Path]:
        """
        Chemin complet vers le binaire détecté.

        Returns:
            Optional[Path]: Chemin ou None si non trouvé.
        """
        if not self._detected:
            self.detect()
        return self._binary_path

    @property
    def binary_name(self) -> Optional[str]:
        """
        Nom du binaire détecté (ex: "magick.exe").

        Returns:
            Optional[str]: Nom ou None.
        """
        path = self.binary_path
        return path.name if path else None

    @property
    def version(self) -> Optional[str]:
        """
        Version d'ImageMagick installée.

        Returns:
            Optional[str]: Chaîne de version ou None.
        """
        if not self._detected:
            self.detect()
        return self._version

    @property
    def is_available(self) -> bool:
        """True si ImageMagick a été détecté."""
        if not self._detected:
            return self.detect()
        return True

    # ------------------------------------------------------------------
    # Utilitaires
    # ------------------------------------------------------------------

    @property
    def download_url(self) -> str:
        """URL de téléchargement d'ImageMagick pour Windows."""
        return IMAGEMAGICK_DOWNLOAD_URL

    @property
    def direct_download_url(self) -> str:
        """URL de téléchargement direct (Windows 64-bit)."""
        return IMAGEMAGICK_DIRECT_DOWNLOAD

    @classmethod
    def check_system(cls) -> dict:
        """
        Effectue un diagnostic complet de l'environnement.

        Returns:
            dict: Rapport de diagnostic avec statut, version, chemin, etc.
        """
        detector = cls()
        available = detector.detect()

        return {
            "available": available,
            "binary_path": str(detector.binary_path) if detector.binary_path else None,
            "version": detector.version,
            "platform": platform.platform(),
            "is_windows": platform.system() == "Windows",
            "download_url": detector.download_url,
        }


# ==============================================================================
# Instance singleton pour usage global
# ==============================================================================

_detector_instance: Optional[ImageMagickDetector] = None


def get_detector() -> ImageMagickDetector:
    """Retourne l'instance unique du détecteur (singleton)."""
    global _detector_instance
    if _detector_instance is None:
        _detector_instance = ImageMagickDetector()
    return _detector_instance


def is_imagemagick_available() -> bool:
    """Raccourci pour vérifier rapidement si ImageMagick est disponible."""
    return get_detector().is_available

