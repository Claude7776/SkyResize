"""
imagemagick.py
==============

Wrapper autour du binaire ImageMagick (`magick` ou `convert`), exécuté via
`subprocess`. Ce module encapsule toutes les interactions bas niveau avec
ImageMagick : redimensionnement, conversion PDF <-> image, récupération
d'informations sur un fichier.

Aucun autre module du projet ne doit appeler `subprocess` directement pour
manipuler des images : tout doit transiter par `ImageMagickWrapper`.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from src.constants import (
    IMAGEMAGICK_BINARY_CANDIDATES,
    IMAGEMAGICK_DEFAULT_TIMEOUT,
)
from src.logger import get_logger

logger = get_logger(__name__)


# ==============================================================================
# Exceptions
# ==============================================================================

class ImageMagickNotFoundError(Exception):
    """Levée lorsque aucun binaire ImageMagick n'est détecté sur le système."""


class ImageMagickExecutionError(Exception):
    """Levée lorsqu'une commande ImageMagick échoue (code retour != 0)."""

    def __init__(self, command: list[str], returncode: int, stderr: str) -> None:
        self.command = command
        self.returncode = returncode
        self.stderr = stderr
        super().__init__(
            f"La commande ImageMagick a échoué (code {returncode}) : "
            f"{' '.join(command)}\n{stderr.strip()}"
        )


# ==============================================================================
# Structures de résultat
# ==============================================================================

@dataclass(frozen=True)
class ImageInfo:
    """
    Informations extraites d'un fichier image/PDF via `identify`.

    Attributes:
        width_px: Largeur en pixels.
        height_px: Hauteur en pixels.
        dpi_x: Résolution horizontale (DPI).
        dpi_y: Résolution verticale (DPI).
        format: Format du fichier (ex: "PNG", "JPEG", "PDF").
    """

    width_px: int
    height_px: int
    dpi_x: float
    dpi_y: float
    format: str


# ==============================================================================
# Wrapper ImageMagick
# ==============================================================================

class ImageMagickWrapper:
    """
    Encapsule tous les appels subprocess vers ImageMagick.

    Détecte automatiquement le binaire disponible sur le système
    (ImageMagick 7+ utilise `magick`, les versions plus anciennes ou
    certaines distributions Linux utilisent encore `convert`/`identify`).
    """

    def __init__(self, timeout: int = IMAGEMAGICK_DEFAULT_TIMEOUT) -> None:
        """
        Args:
            timeout: Délai maximum (secondes) accordé à chaque commande.

        Raises:
            ImageMagickNotFoundError: si aucun binaire ImageMagick n'est
                trouvé dans le PATH du système.
        """
        self.timeout = timeout
        self._binary = self._detect_binary()
        logger.debug(f"Binaire ImageMagick détecté : {self._binary}")

    # -------------------------------------------------------------------
    # Détection du binaire
    # -------------------------------------------------------------------

    @staticmethod
    def _detect_binary() -> str:
        """
        Recherche le premier binaire ImageMagick disponible dans le PATH.

        Returns:
            str: nom du binaire trouvé (ex: "magick").

        Raises:
            ImageMagickNotFoundError: si aucun binaire n'est trouvé.
        """
        for candidate in IMAGEMAGICK_BINARY_CANDIDATES:
            if shutil.which(candidate):
                return candidate

        raise ImageMagickNotFoundError(
            "ImageMagick est introuvable sur ce système. "
            "Installez-le puis relancez ./install.sh."
        )

    @staticmethod
    def is_available() -> bool:
        """
        Vérifie sans lever d'exception si ImageMagick est disponible.

        Returns:
            bool: True si un binaire ImageMagick est détecté.
        """
        return any(shutil.which(c) for c in IMAGEMAGICK_BINARY_CANDIDATES)

    def get_version(self) -> str:
        """
        Retourne la chaîne de version d'ImageMagick installée.

        Returns:
            str: première ligne de la sortie de `<binaire> -version`.
        """
        result = self._run([self._binary, "-version"])
        return result.stdout.splitlines()[0] if result.stdout else "Version inconnue"

    # -------------------------------------------------------------------
    # Exécution subprocess bas niveau
    # -------------------------------------------------------------------

    def _run(self, command: list[str]) -> subprocess.CompletedProcess:
        """
        Exécute une commande ImageMagick via subprocess et gère les erreurs.

        Args:
            command: Liste des arguments de la commande à exécuter.

        Returns:
            subprocess.CompletedProcess: résultat de l'exécution.

        Raises:
            ImageMagickExecutionError: si la commande retourne un code
                d'erreur non nul.
            TimeoutError: si la commande dépasse le timeout configuré.
        """
        logger.debug(f"Exécution ImageMagick : {' '.join(command)}")

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            logger.error(f"Timeout ImageMagick dépassé : {' '.join(command)}")
            raise TimeoutError(
                f"La commande ImageMagick a dépassé le délai de "
                f"{self.timeout}s : {' '.join(command)}"
            ) from exc

        if result.returncode != 0:
            logger.error(f"Échec ImageMagick (code {result.returncode}): {result.stderr}")
            raise ImageMagickExecutionError(command, result.returncode, result.stderr)

        return result

    # -------------------------------------------------------------------
    # Informations sur un fichier
    # -------------------------------------------------------------------

    def get_image_info(self, file_path: Path) -> ImageInfo:
        """
        Récupère les informations d'un fichier image ou PDF via `identify`.

        Args:
            file_path: Chemin du fichier à inspecter (première page/frame
                utilisée si le fichier est un PDF multi-pages).

        Returns:
            ImageInfo: informations extraites du fichier.
        """
        identify_bin = "identify" if self._binary == "convert" else self._binary
        format_string = "%w|%h|%x|%y|%m"
        args = [identify_bin]
        if identify_bin == self._binary and self._binary == "magick":
            args.append("identify")
        args += ["-units", "PixelsPerInch", "-format", format_string, f"{file_path}[0]"]

        result = self._run(args)
        width_str, height_str, dpi_x_str, dpi_y_str, fmt = result.stdout.strip().split("|")

        return ImageInfo(
            width_px=int(width_str),
            height_px=int(height_str),
            dpi_x=float(dpi_x_str) if dpi_x_str else 0.0,
            dpi_y=float(dpi_y_str) if dpi_y_str else 0.0,
            format=fmt,
        )

    # -------------------------------------------------------------------
    # Redimensionnement d'image
    # -------------------------------------------------------------------

    def resize_image(
        self,
        input_path: Path,
        output_path: Path,
        width_px: int,
        height_px: int,
        dpi: int,
        maintain_aspect_ratio: bool = False,
    ) -> Path:
        """
        Redimensionne une image aux dimensions exactes demandées.

        Args:
            input_path: Fichier image source (PNG/JPG).
            output_path: Fichier image de destination.
            width_px: Largeur cible en pixels.
            height_px: Hauteur cible en pixels.
            dpi: Résolution cible en DPI, injectée dans les métadonnées.
            maintain_aspect_ratio: Si True, l'image est redimensionnée en
                conservant ses proportions (peut ne pas remplir exactement
                les dimensions cibles). Si False (par défaut), l'image est
                étirée/recadrée pour correspondre exactement aux dimensions
                demandées (comportement attendu pour KDP).

        Returns:
            Path: chemin du fichier généré.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)

        geometry = f"{width_px}x{height_px}"
        if not maintain_aspect_ratio:
            geometry += "!"  # "!" force les dimensions exactes (ignore le ratio)

        args = self._base_args() + [
            "-density", str(dpi),
            str(input_path),
            "-resize", geometry,
            "-background", "white",
            "-alpha", "remove",
            "-alpha", "off",
            "-units", "PixelsPerInch",
            "-density", str(dpi),
            str(output_path),
        ]

        self._run(args)
        logger.info(f"Image redimensionnée : {input_path.name} -> {output_path.name} ({geometry})")
        return output_path

    # -------------------------------------------------------------------
    # Conversion PDF -> PNG
    # -------------------------------------------------------------------

    def pdf_to_images(
        self,
        pdf_path: Path,
        output_dir: Path,
        dpi: int,
        prefix: str = "page",
    ) -> list[Path]:
        """
        Convertit chaque page d'un PDF en une image PNG distincte.

        Args:
            pdf_path: Fichier PDF source.
            output_dir: Répertoire de destination des images générées.
            dpi: Résolution de rendu en DPI.
            prefix: Préfixe des fichiers générés (ex: "page" -> page-0.png).

        Returns:
            list[Path]: liste triée des chemins des images générées.
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        output_pattern = output_dir / f"{prefix}-%d.png"

        args = self._base_args() + [
            "-density", str(dpi),
            str(pdf_path),
            "-quality", "100",
            str(output_pattern),
        ]

        self._run(args)

        generated = sorted(
            output_dir.glob(f"{prefix}-*.png"),
            key=lambda p: int(p.stem.split("-")[-1]),
        )
        logger.info(f"PDF converti en {len(generated)} image(s) : {pdf_path.name}")
        return generated

    # -------------------------------------------------------------------
    # Conversion image(s) -> PDF
    # -------------------------------------------------------------------

    def images_to_pdf(
        self,
        image_paths: list[Path],
        output_pdf: Path,
        dpi: int,
    ) -> Path:
        """
        Assemble une ou plusieurs images en un unique fichier PDF.

        Args:
            image_paths: Liste ordonnée des images à assembler.
            output_pdf: Chemin du fichier PDF de destination.
            dpi: Résolution à injecter dans le PDF généré.

        Returns:
            Path: chemin du fichier PDF généré.

        Raises:
            ValueError: si `image_paths` est vide.
        """
        if not image_paths:
            raise ValueError("Aucune image fournie pour la conversion en PDF.")

        output_pdf.parent.mkdir(parents=True, exist_ok=True)

        args = self._base_args() + [
            "-density", str(dpi),
            *[str(p) for p in image_paths],
            str(output_pdf),
        ]

        self._run(args)
        logger.info(f"{len(image_paths)} image(s) assemblée(s) en PDF : {output_pdf.name}")
        return output_pdf

    # -------------------------------------------------------------------
    # Redimensionnement direct d'un PDF (page par page)
    # -------------------------------------------------------------------

    def resize_pdf(
        self,
        input_pdf: Path,
        output_pdf: Path,
        width_px: int,
        height_px: int,
        dpi: int,
    ) -> Path:
        """
        Redimensionne toutes les pages d'un PDF aux dimensions exactes
        demandées, en le reconvertissant page par page.

        Args:
            input_pdf: Fichier PDF source.
            output_pdf: Fichier PDF de destination.
            width_px: Largeur cible en pixels par page.
            height_px: Hauteur cible en pixels par page.
            dpi: Résolution cible en DPI.

        Returns:
            Path: chemin du fichier PDF généré.
        """
        geometry = f"{width_px}x{height_px}!"
        output_pdf.parent.mkdir(parents=True, exist_ok=True)

        args = self._base_args() + [
            "-density", str(dpi),
            str(input_pdf),
            "-resize", geometry,
            "-background", "white",
            "-alpha", "remove",
            "-alpha", "off",
            "-units", "PixelsPerInch",
            "-density", str(dpi),
            str(output_pdf),
        ]

        self._run(args)
        logger.info(f"PDF redimensionné : {input_pdf.name} -> {output_pdf.name} ({geometry})")
        return output_pdf

    # -------------------------------------------------------------------
    # Helpers internes
    # -------------------------------------------------------------------

    def _base_args(self) -> list[str]:
        """
        Retourne les premiers arguments de commande à utiliser selon le
        binaire détecté (ImageMagick 7 "magick" vs héritage "convert").

        Returns:
            list[str]: arguments de base à préfixer à toute commande.
        """
        return [self._binary] if self._binary != "magick" else [self._binary, "convert"]
