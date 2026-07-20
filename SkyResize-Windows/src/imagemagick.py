"""
imagemagick.py — Wrapper autour du binaire ImageMagick (magick.exe) pour Windows.

Encapsule tous les appels subprocess vers ImageMagick :
    - redimensionnement d'images
    - conversion PDF <-> image
    - récupération d'informations (dimensions, DPI, format)
    - conversion entre formats (PNG, JPG, PDF)

Toute interaction bas niveau avec ImageMagick passe par ce module.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from src.config import IMAGEMAGICK_TIMEOUT
from src.detector import ImageMagickDetector, ImageMagickNotFoundError, get_detector
from src.logger import get_logger
from src.utils import format_bytes, format_dimensions

logger = get_logger(__name__)


# ==============================================================================
# Exceptions
# ==============================================================================

class ImageMagickExecutionError(Exception):
    """Levée lorsqu'une commande ImageMagick échoue."""

    def __init__(self, command: list[str], returncode: int, stderr: str) -> None:
        self.command = command
        self.returncode = returncode
        self.stderr = stderr
        super().__init__(
            f"Échec ImageMagick (code {returncode}) : "
            f"{' '.join(command)}\n{stderr.strip()}"
        )


# ==============================================================================
# Structures de données
# ==============================================================================

@dataclass(frozen=True)
class ImageInfo:
    """
    Informations extraites d'un fichier image/PDF.

    Attributes:
        width_px: Largeur en pixels.
        height_px: Hauteur en pixels.
        dpi_x: Résolution horizontale (DPI).
        dpi_y: Résolution verticale (DPI).
        format: Format du fichier (ex: "PNG", "JPEG", "PDF").
        file_size_bytes: Taille du fichier en octets.
    """

    width_px: int
    height_px: int
    dpi_x: float
    dpi_y: float
    format: str
    file_size_bytes: int = 0

    @property
    def file_size_str(self) -> str:
        """Taille formatée du fichier."""
        return format_bytes(self.file_size_bytes)

    @property
    def aspect_ratio(self) -> float:
        """Ratio largeur / hauteur."""
        return self.width_px / self.height_px if self.height_px else 1.0

    @property
    def megapixels(self) -> float:
        """Mégapixels de l'image."""
        return (self.width_px * self.height_px) / 1_000_000

    def __str__(self) -> str:
        return (
            f"{self.format} | {format_dimensions(self.width_px, self.height_px)}"
            f" | {self.dpi_x:.0f}x{self.dpi_y:.0f} DPI"
        )


# ==============================================================================
# Wrapper
# ==============================================================================

class ImageMagickWrapper:
    """
    Wrapper complet autour des commandes ImageMagick.

    Détecte automatiquement le binaire via ImageMagickDetector.
    """

    def __init__(
        self,
        detector: Optional[ImageMagickDetector] = None,
        timeout: int = IMAGEMAGICK_TIMEOUT,
    ) -> None:
        """
        Args:
            detector: Détecteur à utiliser (créé automatiquement).
            timeout: Timeout max par commande (secondes).

        Raises:
            ImageMagickNotFoundError: si aucun binaire trouvé.
        """
        self.detector = detector or get_detector()
        self.timeout = timeout

        if not self.detector.detect():
            raise ImageMagickNotFoundError()

        self._binary = str(self.detector.binary_path)
        logger.info(f"ImageMagick initialisé : {self._binary}")

    # ------------------------------------------------------------------
    # Exécution bas niveau
    # ------------------------------------------------------------------

    def _run(self, command: list[str]) -> subprocess.CompletedProcess:
        """
        Exécute une commande ImageMagick via subprocess.

        Args:
            command: Arguments de la commande.

        Returns:
            subprocess.CompletedProcess: résultat.

        Raises:
            ImageMagickExecutionError: si code retour != 0.
            TimeoutError: si timeout dépassé.
        """
        logger.debug(f"Exécution : {' '.join(command)}")

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            logger.error(f"Timeout ({self.timeout}s) : {' '.join(command)}")
            raise TimeoutError(
                f"La commande a dépassé {self.timeout}s : {' '.join(command)}"
            ) from exc

        if result.returncode != 0:
            logger.error(f"Échec (code {result.returncode}) : {result.stderr}")
            raise ImageMagickExecutionError(command, result.returncode, result.stderr)

        return result

    # ------------------------------------------------------------------
    # Informations fichier
    # ------------------------------------------------------------------

    def get_image_info(self, file_path: Path) -> ImageInfo:
        """
        Récupère les informations détaillées d'un fichier.

        Args:
            file_path: Chemin du fichier à inspecter.

        Returns:
            ImageInfo: informations extraites.
        """
        format_string = "%w|%h|%x|%y|%m"
        args = [
            self._binary, "identify",
            "-units", "PixelsPerInch",
            "-format", format_string,
            f"{file_path}[0]",
        ]

        result = self._run(args)
        parts = result.stdout.strip().split("|")

        if len(parts) < 5:
            raise ValueError(f"Format de sortie inattendu : {result.stdout}")

        file_size = file_path.stat().st_size if file_path.exists() else 0

        return ImageInfo(
            width_px=int(parts[0]),
            height_px=int(parts[1]),
            dpi_x=float(parts[2]) if parts[2] else 0.0,
            dpi_y=float(parts[3]) if parts[3] else 0.0,
            format=parts[4].strip(),
            file_size_bytes=file_size,
        )

    # ------------------------------------------------------------------
    # Redimensionnement
    # ------------------------------------------------------------------

    def resize_image(
        self,
        input_path: Path,
        output_path: Path,
        width_px: int,
        height_px: int,
        dpi: int,
        maintain_aspect_ratio: bool = False,
        quality: int = 92,
    ) -> Path:
        """
        Redimensionne une image aux dimensions exactes demandées.

        Args:
            input_path: Source.
            output_path: Destination.
            width_px: Largeur cible.
            height_px: Hauteur cible.
            dpi: Résolution cible (DPI).
            maintain_aspect_ratio: Si True, préserve le ratio.
            quality: Qualité JPEG (1-100).

        Returns:
            Path: chemin du fichier généré.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)

        geometry = f"{width_px}x{height_px}"
        if not maintain_aspect_ratio:
            geometry += "!"

        args = [
            self._binary, "convert",
            "-density", str(dpi),
            str(input_path),
            "-resize", geometry,
            "-background", "white",
            "-alpha", "remove",
            "-alpha", "off",
            "-units", "PixelsPerInch",
            "-density", str(dpi),
            "-quality", str(quality),
            str(output_path),
        ]

        self._run(args)
        logger.info(
            f"Redimensionné : {input_path.name} -> {output_path.name} "
            f"({geometry} @ {dpi} DPI)"
        )
        return output_path

    # ------------------------------------------------------------------
    # Conversion PDF -> Images
    # ------------------------------------------------------------------

    def pdf_to_images(
        self,
        pdf_path: Path,
        output_dir: Path,
        dpi: int = 300,
        prefix: str = "page",
        format: str = "png",
    ) -> list[Path]:
        """
        Convertit un PDF en images (une page = une image).

        Args:
            pdf_path: Fichier PDF source.
            output_dir: Répertoire de destination.
            dpi: Résolution de rendu.
            prefix: Préfixe des fichiers générés.
            format: Format de sortie ("png" ou "jpg").

        Returns:
            list[Path]: Chemins des images générées, triés.
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        output_pattern = output_dir / f"{prefix}-%d.{format}"

        args = [
            self._binary, "convert",
            "-density", str(dpi),
            str(pdf_path),
            "-quality", "100",
            str(output_pattern),
        ]

        self._run(args)

        generated = sorted(
            output_dir.glob(f"{prefix}-*.{format}"),
            key=lambda p: int(p.stem.split("-")[-1]),
        )
        logger.info(f"PDF -> {len(generated)} image(s) : {pdf_path.name}")
        return generated

    # ------------------------------------------------------------------
    # Conversion Images -> PDF
    # ------------------------------------------------------------------

    def images_to_pdf(
        self,
        image_paths: list[Path],
        output_pdf: Path,
        dpi: int = 300,
    ) -> Path:
        """
        Assemble une ou plusieurs images en un unique PDF.

        Args:
            image_paths: Images sources (ordonnées).
            output_pdf: PDF destination.
            dpi: Résolution à injecter.

        Returns:
            Path: chemin du PDF généré.
        """
        if not image_paths:
            raise ValueError("Aucune image fournie")

        output_pdf.parent.mkdir(parents=True, exist_ok=True)

        args = [
            self._binary, "convert",
            "-density", str(dpi),
            *[str(p) for p in image_paths],
            str(output_pdf),
        ]

        self._run(args)
        logger.info(f"{len(image_paths)} image(s) -> PDF : {output_pdf.name}")
        return output_pdf

    # ------------------------------------------------------------------
    # Conversion de format
    # ------------------------------------------------------------------

    def convert_format(
        self,
        input_path: Path,
        output_path: Path,
        quality: int = 92,
        dpi: Optional[int] = None,
    ) -> Path:
        """
        Convertit un fichier d'un format à un autre.

        Args:
            input_path: Fichier source.
            output_path: Fichier destination (l'extension détermine le format).
            quality: Qualité (1-100).
            dpi: Résolution cible (optionnelle).

        Returns:
            Path: chemin du fichier généré.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)

        args = [self._binary, "convert", str(input_path)]

        if dpi:
            args.extend(["-density", str(dpi), "-units", "PixelsPerInch"])

        args.extend(["-quality", str(quality), str(output_path)])

        self._run(args)
        logger.info(f"Converti : {input_path.name} -> {output_path.name}")
        return output_path

    # ------------------------------------------------------------------
    # Redimensionnement PDF
    # ------------------------------------------------------------------

    def resize_pdf(
        self,
        input_pdf: Path,
        output_pdf: Path,
        width_px: int,
        height_px: int,
        dpi: int = 300,
    ) -> Path:
        """
        Redimensionne toutes les pages d'un PDF.

        Args:
            input_pdf: PDF source.
            output_pdf: PDF destination.
            width_px: Largeur cible.
            height_px: Hauteur cible.
            dpi: Résolution.

        Returns:
            Path: chemin du PDF généré.
        """
        geometry = f"{width_px}x{height_px}!"
        output_pdf.parent.mkdir(parents=True, exist_ok=True)

        args = [
            self._binary, "convert",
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
        logger.info(
            f"PDF redimensionné : {input_pdf.name} -> {output_pdf.name} ({geometry} @ {dpi} DPI)"
        )
        return output_pdf

    # ------------------------------------------------------------------
    # Utilitaires
    # ------------------------------------------------------------------

    def get_version(self) -> str:
        """Retourne la version d'ImageMagick installée."""
        try:
            result = self._run([self._binary, "-version"])
            return result.stdout.splitlines()[0].strip() if result.stdout else "Version inconnue"
        except Exception:
            return "Version inconnue"

