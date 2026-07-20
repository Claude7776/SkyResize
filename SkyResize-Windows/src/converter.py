"""
converter.py — Service de conversion et redimensionnement (PNG/JPG/PDF).

Point d'entrée principal pour toutes les opérations de conversion :
    - Redimensionnement d'images/PDF aux dimensions exactes
    - Conversion entre formats (PNG, JPG, PDF)
    - PDF → images, images → PDF
    - Récupération d'informations sur un fichier

Utilise ImageMagickWrapper (bas niveau) pour les opérations subprocess.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from src.config import DEFAULT_DPI, SUPPORTED_IMAGE_EXTENSIONS
from src.imagemagick import ImageMagickWrapper, ImageInfo
from src.logger import get_logger
from src.utils import is_supported_extension, safe_stem

logger = get_logger(__name__)


# ==============================================================================
# Exceptions
# ==============================================================================

class ConversionError(Exception):
    """Exception levée lorsqu'une conversion échoue."""

    def __init__(self, message: str, details: Optional[str] = None) -> None:
        self.details = details
        super().__init__(message)


class UnsupportedFormatError(ConversionError):
    """Format de fichier non supporté."""

    def __init__(self, extension: str, supported: tuple[str, ...]) -> None:
        super().__init__(
            f"Format non supporté '{extension}'. "
            f"Formats acceptés : {', '.join(supported)}"
        )


class ValidationError(ConversionError):
    """Le fichier source est invalide (inexistant, vide, corrompu)."""


# ==============================================================================
# Structures de résultat
# ==============================================================================

@dataclass(frozen=True)
class ConversionResult:
    """
    Résultat d'une opération de conversion.

    Attributes:
        output_path: Chemin du fichier généré.
        width_px: Largeur finale en pixels.
        height_px: Hauteur finale en pixels.
        dpi: Résolution finale en DPI.
        output_size_bytes: Taille du fichier généré en octets.
        additional_files: Fichiers supplémentaires générés (ex: pages PDF).
        source_info: Informations sur le fichier source (optionnel).
    """

    output_path: Path
    width_px: int
    height_px: int
    dpi: int
    output_size_bytes: int = 0
    additional_files: list[Path] = ()
    source_info: Optional[ImageInfo] = None

    def __post_init__(self) -> None:
        """Calcule la taille du fichier de sortie si non fournie."""
        if self.output_size_bytes == 0 and self.output_path.exists():
            object.__setattr__(self, "output_size_bytes", self.output_path.stat().st_size)

    @property
    def output_size_str(self) -> str:
        """Taille formatée du fichier de sortie."""
        from src.utils import format_bytes
        return format_bytes(self.output_size_bytes)

    @property
    def dimensions_str(self) -> str:
        """Dimensions formatées."""
        from src.utils import format_dimensions
        return format_dimensions(self.width_px, self.height_px)


# ==============================================================================
# Service de conversion
# ==============================================================================

class FileConverter:
    """
    Service principal de conversion et redimensionnement.

    Orchestre les opérations ImageMagick et expose une API simple pour
    les couches supérieures (GUI, CLI).

    Utilisation :
        converter = FileConverter()
        result = converter.resize(input_path, output_path, 1200, 1800, 300)
    """

    def __init__(
        self,
        imagemagick: Optional[ImageMagickWrapper] = None,
        dpi: int = DEFAULT_DPI,
    ) -> None:
        """
        Args:
            imagemagick: Instance ImageMagickWrapper (créée auto si None).
            dpi: Résolution par défaut pour les conversions.
        """
        self.imagemagick = imagemagick or ImageMagickWrapper()
        self.dpi = dpi

    # ------------------------------------------------------------------
    # Redimensionnement
    # ------------------------------------------------------------------

    def resize(
        self,
        input_path: Path,
        output_path: Path,
        width_px: int,
        height_px: int,
        dpi: Optional[int] = None,
        maintain_aspect_ratio: bool = False,
    ) -> ConversionResult:
        """
        Redimensionne une image ou un PDF aux dimensions exactes demandées.

        Args:
            input_path: Fichier source (PNG, JPG, PDF).
            output_path: Fichier de destination.
            width_px: Largeur cible en pixels.
            height_px: Hauteur cible en pixels.
            dpi: Résolution cible (utilise la valeur par défaut si None).
            maintain_aspect_ratio: Si True, préserve le ratio d'affichage.

        Returns:
            ConversionResult: résultat de l'opération.

        Raises:
            ValidationError: si le fichier source est invalide.
            UnsupportedFormatError: si le format n'est pas supporté.
            ConversionError: si la conversion échoue.
        """
        # Validation
        self._validate_source(input_path)
        self._validate_output_extension(output_path)

        resolution = dpi or self.dpi

        try:
            # Récupérer les infos source avant conversion
            source_info = self.imagemagick.get_image_info(input_path)

            # Redimensionner via ImageMagick
            self.imagemagick.resize_image(
                input_path=input_path,
                output_path=output_path,
                width_px=width_px,
                height_px=height_px,
                dpi=resolution,
                maintain_aspect_ratio=maintain_aspect_ratio,
            )

            # Obtenir les infos du fichier généré
            output_info = self.imagemagick.get_image_info(output_path)

            logger.info(
                f"Redimensionné : {input_path.name} -> {output_path.name} "
                f"({width_px}x{height_px}px @ {resolution} DPI)"
            )

            return ConversionResult(
                output_path=output_path,
                width_px=output_info.width_px,
                height_px=output_info.height_px,
                dpi=resolution,
                source_info=source_info,
            )

        except ConversionError:
            raise
        except Exception as exc:
            raise ConversionError(
                f"Échec du redimensionnement de {input_path.name} : {exc}"
            ) from exc

    # ------------------------------------------------------------------
    # Conversion de format
    # ------------------------------------------------------------------

    def convert_format(
        self,
        input_path: Path,
        output_path: Path,
        quality: int = 92,
        dpi: Optional[int] = None,
    ) -> ConversionResult:
        """
        Convertit un fichier d'un format à un autre (ex: PNG → JPG).

        La conversion est déterminée par l'extension du fichier de sortie.

        Args:
            input_path: Fichier source.
            output_path: Fichier destination (l'extension détermine le format).
            quality: Qualité pour les formats avec perte (1-100).
            dpi: Résolution cible (optionnelle).

        Returns:
            ConversionResult: résultat de l'opération.

        Raises:
            ValidationError: si le fichier source est invalide.
            ConversionError: si la conversion échoue.
        """
        self._validate_source(input_path)

        try:
            source_info = self.imagemagick.get_image_info(input_path)

            self.imagemagick.convert_format(
                input_path=input_path,
                output_path=output_path,
                quality=quality,
                dpi=dpi,
            )

            output_info = self.imagemagick.get_image_info(output_path)

            logger.info(
                f"Converti : {input_path.name} -> {output_path.name} "
                f"({output_info.format}, {output_info.width_px}x{output_info.height_px}px)"
            )

            return ConversionResult(
                output_path=output_path,
                width_px=output_info.width_px,
                height_px=output_info.height_px,
                dpi=dpi or self.dpi,
                source_info=source_info,
            )

        except ConversionError:
            raise
        except Exception as exc:
            raise ConversionError(
                f"Échec de la conversion de {input_path.name} : {exc}"
            ) from exc

    # ------------------------------------------------------------------
    # PDF → Images
    # ------------------------------------------------------------------

    def pdf_to_images(
        self,
        pdf_path: Path,
        output_dir: Path,
        dpi: Optional[int] = None,
        prefix: str = "page",
        output_format: str = "png",
    ) -> ConversionResult:
        """
        Convertit toutes les pages d'un PDF en images individuelles.

        Args:
            pdf_path: Fichier PDF source.
            output_dir: Répertoire de destination des images.
            dpi: Résolution de rendu (DPI).
            prefix: Préfixe des fichiers générés (ex: "page" → page-0.png).
            output_format: Format des images de sortie ("png" ou "jpg").

        Returns:
            ConversionResult: résultat listant la 1ʳᵉ page + pages supplémentaires.

        Raises:
            ValidationError: si le PDF source est invalide.
            ConversionError: si la conversion échoue.
        """
        self._validate_source(pdf_path)

        resolution = dpi or self.dpi

        try:
            pages = self.imagemagick.pdf_to_images(
                pdf_path=pdf_path,
                output_dir=output_dir,
                dpi=resolution,
                prefix=prefix,
                format=output_format,
            )

            if not pages:
                raise ConversionError(f"Aucune page générée pour {pdf_path.name}")

            first_page_info = self.imagemagick.get_image_info(pages[0])

            logger.info(
                f"PDF → {len(pages)} image(s) : {pdf_path.name} "
                f"(1ʳᵉ page : {pages[0].name})"
            )

            return ConversionResult(
                output_path=pages[0],
                width_px=first_page_info.width_px,
                height_px=first_page_info.height_px,
                dpi=resolution,
                additional_files=list(pages[1:]),
            )

        except ConversionError:
            raise
        except Exception as exc:
            raise ConversionError(
                f"Échec de la conversion PDF → images pour {pdf_path.name} : {exc}"
            ) from exc

    # ------------------------------------------------------------------
    # Images → PDF
    # ------------------------------------------------------------------

    def images_to_pdf(
        self,
        image_paths: list[Path],
        output_pdf: Path,
        dpi: Optional[int] = None,
    ) -> ConversionResult:
        """
        Assemble une ou plusieurs images en un unique fichier PDF.

        Args:
            image_paths: Images sources, ordonnées.
            output_pdf: Fichier PDF de destination.
            dpi: Résolution à injecter dans le PDF.

        Returns:
            ConversionResult: résultat de l'opération.

        Raises:
            ValidationError: si une image source est invalide.
            ConversionError: si l'assemblage échoue.
        """
        if not image_paths:
            raise ConversionError("Aucune image fournie pour l'assemblage PDF.")

        for img_path in image_paths:
            self._validate_source(img_path)

        resolution = dpi or self.dpi

        try:
            source_info = self.imagemagick.get_image_info(image_paths[0])

            self.imagemagick.images_to_pdf(
                image_paths=image_paths,
                output_pdf=output_pdf,
                dpi=resolution,
            )

            logger.info(
                f"{len(image_paths)} image(s) → PDF : {output_pdf.name} "
                f"({source_info.width_px}x{source_info.height_px}px)"
            )

            return ConversionResult(
                output_path=output_pdf,
                width_px=source_info.width_px,
                height_px=source_info.height_px,
                dpi=resolution,
                source_info=source_info,
            )

        except ConversionError:
            raise
        except Exception as exc:
            raise ConversionError(
                f"Échec de l'assemblage PDF ({len(image_paths)} image(s)) : {exc}"
            ) from exc

    # ------------------------------------------------------------------
    # Informations fichier
    # ------------------------------------------------------------------

    def get_image_info(self, file_path: Path) -> ImageInfo:
        """
        Récupère les informations détaillées d'un fichier image/PDF.

        Args:
            file_path: Chemin du fichier.

        Returns:
            ImageInfo: dimensions, DPI, format, taille.

        Raises:
            ValidationError: si le fichier est invalide.
        """
        self._validate_source(file_path)
        return self.imagemagick.get_image_info(file_path)

    # ------------------------------------------------------------------
    # Helpers internes
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_source(file_path: Path) -> None:
        """
        Vérifie qu'un fichier source est valide avant traitement.

        Args:
            file_path: Chemin du fichier à valider.

        Raises:
            ValidationError: si le fichier n'existe pas, est vide,
                ou a une extension non supportée.
        """
        if not file_path.exists():
            raise ValidationError(f"Le fichier n'existe pas : {file_path}")

        if not file_path.is_file():
            raise ValidationError(f"Ce n'est pas un fichier : {file_path}")

        if file_path.stat().st_size == 0:
            raise ValidationError(f"Le fichier est vide : {file_path}")

        from src.config import SUPPORTED_INPUT_EXTENSIONS
        if not is_supported_extension(file_path, SUPPORTED_INPUT_EXTENSIONS):
            from src.config import SUPPORTED_INPUT_EXTENSIONS
            raise UnsupportedFormatError(
                file_path.suffix.lower(), SUPPORTED_INPUT_EXTENSIONS
            )

    @staticmethod
    def _validate_output_extension(output_path: Path) -> None:
        """
        Vérifie que l'extension de sortie est supportée.

        Args:
            output_path: Chemin de destination.

        Raises:
            UnsupportedFormatError: si l'extension n'est pas supportée.
        """
        from src.config import SUPPORTED_OUTPUT_EXTENSIONS
        if not is_supported_extension(output_path, SUPPORTED_OUTPUT_EXTENSIONS):
            raise UnsupportedFormatError(
                output_path.suffix.lower(), SUPPORTED_OUTPUT_EXTENSIONS
            )

