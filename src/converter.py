"""
converter.py
============

Service de conversion haut niveau, orchestrant les modules `calculator`
(dimensions KDP), `imagemagick` (traitement bas niveau) et `validators`
(vérifications) afin d'offrir une API simple pour :

    - redimensionner une image ou un PDF au format KDP exact
    - convertir un PDF en série d'images PNG
    - convertir une série d'images en PDF

Ce module est le point d'entrée principal utilisé par le CLI et la GUI.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from src.calculator import CoverDimensions, InteriorDimensions, KDPCalculator
from src.constants import DEFAULT_DPI, PaperType, SUPPORTED_PDF_EXTENSION
from src.imagemagick import ImageMagickWrapper
from src.logger import get_logger
from src.validators import ValidationError, validate_input_file

logger = get_logger(__name__)


# ==============================================================================
# Exceptions
# ==============================================================================

class ConversionError(Exception):
    """Exception levée lorsqu'une opération de conversion échoue."""


# ==============================================================================
# Structures de résultat
# ==============================================================================

@dataclass(frozen=True)
class ConversionResult:
    """
    Résultat d'une opération de conversion/redimensionnement.

    Attributes:
        output_path: Chemin du fichier principal généré.
        additional_files: Fichiers supplémentaires générés (ex: pages
            individuelles issues d'une conversion PDF -> images).
        width_px: Largeur finale en pixels.
        height_px: Hauteur finale en pixels.
        dpi: Résolution finale en DPI.
    """

    output_path: Path
    additional_files: list[Path]
    width_px: int
    height_px: int
    dpi: int


# ==============================================================================
# Service de conversion
# ==============================================================================

class FileConverter:
    """
    Service principal de conversion et redimensionnement de fichiers pour
    Amazon KDP. Combine calculs de dimensions et exécution ImageMagick.
    """

    def __init__(
        self,
        dpi: int = DEFAULT_DPI,
        imagemagick: Optional[ImageMagickWrapper] = None,
        calculator: Optional[KDPCalculator] = None,
    ) -> None:
        """
        Args:
            dpi: Résolution par défaut utilisée pour les conversions.
            imagemagick: Instance de ImageMagickWrapper à utiliser (créée
                automatiquement si non fournie).
            calculator: Instance de KDPCalculator à utiliser (créée
                automatiquement si non fournie).
        """
        self.dpi = dpi
        self.imagemagick = imagemagick or ImageMagickWrapper()
        self.calculator = calculator or KDPCalculator(dpi=dpi)

    # -------------------------------------------------------------------
    # Redimensionnement générique (intérieur de livre)
    # -------------------------------------------------------------------

    def resize_interior_to_kdp(
        self,
        input_path: Path,
        output_path: Path,
        trim_size_key: str,
        apply_bleed: bool = False,
    ) -> ConversionResult:
        """
        Redimensionne un fichier (image ou PDF) aux dimensions exactes
        d'une page intérieure KDP pour le format de trim demandé.

        Args:
            input_path: Fichier source (PNG/JPG/PDF).
            output_path: Fichier de destination.
            trim_size_key: Clé du format de trim KDP (ex: "6x9").
            apply_bleed: True pour inclure le fond perdu.

        Returns:
            ConversionResult: résultat de l'opération.

        Raises:
            ConversionError: si le fichier source est invalide ou si la
                conversion échoue.
        """
        self._validate_source(input_path)

        dimensions: InteriorDimensions = self.calculator.calculate_interior_dimensions(
            trim_size_key, apply_bleed=apply_bleed
        )

        try:
            if input_path.suffix.lower() == SUPPORTED_PDF_EXTENSION:
                self.imagemagick.resize_pdf(
                    input_path, output_path,
                    dimensions.width_px, dimensions.height_px, self.dpi,
                )
            else:
                self.imagemagick.resize_image(
                    input_path, output_path,
                    dimensions.width_px, dimensions.height_px, self.dpi,
                )
        except Exception as exc:
            raise ConversionError(
                f"Échec du redimensionnement de {input_path.name} : {exc}"
            ) from exc

        return ConversionResult(
            output_path=output_path,
            additional_files=[],
            width_px=dimensions.width_px,
            height_px=dimensions.height_px,
            dpi=self.dpi,
        )

    # -------------------------------------------------------------------
    # Redimensionnement de couverture complète
    # -------------------------------------------------------------------

    def resize_cover_to_kdp(
        self,
        input_path: Path,
        output_path: Path,
        trim_size_key: str,
        page_count: int,
        paper_type: str = PaperType.WHITE,
        bleed_in: Optional[float] = None,
    ) -> ConversionResult:
        """
        Redimensionne une image de couverture aux dimensions complètes
        KDP (1re de couverture + dos + 4e de couverture + fond perdu).

        Args:
            input_path: Fichier image source de la couverture complète.
            output_path: Fichier de destination.
            trim_size_key: Clé du format de trim (ex: "6x9").
            page_count: Nombre total de pages du livre.
            paper_type: Type de papier utilisé pour l'intérieur.
            bleed_in: Fond perdu personnalisé (pouces). Utilise la valeur
                par défaut KDP si non spécifié.

        Returns:
            ConversionResult: résultat de l'opération.

        Raises:
            ConversionError: si le fichier source est invalide ou si la
                conversion échoue.
        """
        self._validate_source(input_path)

        kwargs = {} if bleed_in is None else {"bleed_in": bleed_in}
        dimensions: CoverDimensions = self.calculator.calculate_cover_dimensions(
            trim_size_key, page_count, paper_type, **kwargs
        )

        try:
            self.imagemagick.resize_image(
                input_path, output_path,
                dimensions.total_width_px, dimensions.total_height_px, self.dpi,
            )
        except Exception as exc:
            raise ConversionError(
                f"Échec du redimensionnement de la couverture {input_path.name} : {exc}"
            ) from exc

        logger.info(
            f"Couverture générée : {output_path.name} "
            f"({dimensions.total_width_px}x{dimensions.total_height_px}px, "
            f"dos={dimensions.spine.inches:.4f}in)"
        )

        return ConversionResult(
            output_path=output_path,
            additional_files=[],
            width_px=dimensions.total_width_px,
            height_px=dimensions.total_height_px,
            dpi=self.dpi,
        )

    # -------------------------------------------------------------------
    # PDF -> Images
    # -------------------------------------------------------------------

    def pdf_to_images(
        self,
        pdf_path: Path,
        output_dir: Path,
        prefix: str = "page",
    ) -> ConversionResult:
        """
        Convertit chaque page d'un PDF en une image PNG séparée.

        Args:
            pdf_path: Fichier PDF source.
            output_dir: Répertoire de destination.
            prefix: Préfixe des fichiers générés.

        Returns:
            ConversionResult: résultat listant toutes les pages générées.

        Raises:
            ConversionError: si le PDF est invalide ou si la conversion
                échoue.
        """
        self._validate_source(pdf_path)

        try:
            pages = self.imagemagick.pdf_to_images(
                pdf_path, output_dir, self.dpi, prefix=prefix
            )
        except Exception as exc:
            raise ConversionError(
                f"Échec de la conversion PDF -> images pour {pdf_path.name} : {exc}"
            ) from exc

        if not pages:
            raise ConversionError(f"Aucune page générée pour {pdf_path.name}")

        first_page_info = self.imagemagick.get_image_info(pages[0])

        return ConversionResult(
            output_path=pages[0],
            additional_files=pages[1:],
            width_px=first_page_info.width_px,
            height_px=first_page_info.height_px,
            dpi=self.dpi,
        )

    # -------------------------------------------------------------------
    # Images -> PDF
    # -------------------------------------------------------------------

    def images_to_pdf(
        self,
        image_paths: list[Path],
        output_pdf: Path,
    ) -> ConversionResult:
        """
        Assemble une série d'images en un unique fichier PDF.

        Args:
            image_paths: Liste ordonnée des images sources.
            output_pdf: Fichier PDF de destination.

        Returns:
            ConversionResult: résultat de l'opération.

        Raises:
            ConversionError: si une image source est invalide ou si la
                conversion échoue.
        """
        for image_path in image_paths:
            self._validate_source(image_path)

        try:
            self.imagemagick.images_to_pdf(image_paths, output_pdf, self.dpi)
        except Exception as exc:
            raise ConversionError(
                f"Échec de l'assemblage en PDF ({len(image_paths)} image(s)) : {exc}"
            ) from exc

        first_image_info = self.imagemagick.get_image_info(image_paths[0])

        return ConversionResult(
            output_path=output_pdf,
            additional_files=[],
            width_px=first_image_info.width_px,
            height_px=first_image_info.height_px,
            dpi=self.dpi,
        )

    # -------------------------------------------------------------------
    # Helpers internes
    # -------------------------------------------------------------------

    @staticmethod
    def _validate_source(file_path: Path) -> None:
        """
        Valide un fichier source avant traitement et convertit toute
        ValidationError en ConversionError.

        Args:
            file_path: Fichier à valider.

        Raises:
            ConversionError: si le fichier est invalide.
        """
        result = validate_input_file(file_path)
        try:
            result.raise_if_invalid()
        except ValidationError as exc:
            raise ConversionError(str(exc)) from exc

        for warning in result.warnings:
            logger.warning(warning)
