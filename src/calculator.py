"""
calculator.py
=============

Moteur de calcul des dimensions Amazon KDP : conversions d'unités
(pouces/mm/pixels), calcul de l'épaisseur du dos (spine width), et calcul
des dimensions complètes de couverture (front + dos + back + bleed).

Toutes les formules sont basées sur les spécifications officielles
Amazon KDP pour l'impression à la demande.
"""

from __future__ import annotations

from dataclasses import dataclass

from src.constants import (
    DEFAULT_BLEED_INCHES,
    DEFAULT_DPI,
    INCH_TO_MM,
    KDP_TRIM_SIZES,
    MM_TO_INCH,
    PAPER_THICKNESS_INCHES,
    TrimSize,
)
from src.logger import get_logger
from src.validators import (
    ValidationError,
    validate_page_count,
    validate_paper_type,
    validate_trim_size_key,
)

logger = get_logger(__name__)


# ==============================================================================
# Exceptions
# ==============================================================================

class CalculationError(Exception):
    """Exception levée lorsqu'un calcul ne peut pas être effectué."""


def _validate_or_raise(result, message_prefix: str = "") -> None:
    """
    Convertit un échec de ValidationResult en CalculationError, afin que
    tous les calculs de ce module lèvent un type d'exception cohérent.

    Args:
        result: ValidationResult à vérifier.
        message_prefix: Préfixe optionnel ajouté au message d'erreur.

    Raises:
        CalculationError: si le résultat de validation est invalide.
    """
    try:
        result.raise_if_invalid()
    except ValidationError as exc:
        raise CalculationError(f"{message_prefix}{exc}") from exc


# ==============================================================================
# Conversions d'unités
# ==============================================================================

def inches_to_mm(inches: float) -> float:
    """Convertit des pouces en millimètres."""
    return inches * INCH_TO_MM


def mm_to_inches(mm: float) -> float:
    """Convertit des millimètres en pouces."""
    return mm * MM_TO_INCH


def inches_to_pixels(inches: float, dpi: int = DEFAULT_DPI) -> int:
    """
    Convertit des pouces en pixels pour une résolution (DPI) donnée.

    Args:
        inches: Valeur en pouces.
        dpi: Résolution en points par pouce.

    Returns:
        int: valeur en pixels, arrondie à l'entier le plus proche.
    """
    return round(inches * dpi)


def mm_to_pixels(mm: float, dpi: int = DEFAULT_DPI) -> int:
    """
    Convertit des millimètres en pixels pour une résolution (DPI) donnée.

    Args:
        mm: Valeur en millimètres.
        dpi: Résolution en points par pouce.

    Returns:
        int: valeur en pixels, arrondie à l'entier le plus proche.
    """
    return inches_to_pixels(mm_to_inches(mm), dpi)


def pixels_to_inches(pixels: int, dpi: int = DEFAULT_DPI) -> float:
    """Convertit des pixels en pouces pour une résolution (DPI) donnée."""
    return pixels / dpi


def pixels_to_mm(pixels: int, dpi: int = DEFAULT_DPI) -> float:
    """Convertit des pixels en millimètres pour une résolution (DPI) donnée."""
    return inches_to_mm(pixels_to_inches(pixels, dpi))


# ==============================================================================
# Structures de résultat
# ==============================================================================

@dataclass(frozen=True)
class SpineWidth:
    """
    Épaisseur calculée du dos (spine) d'un livre.

    Attributes:
        inches: Épaisseur en pouces.
        mm: Épaisseur en millimètres.
        pixels: Épaisseur en pixels (à la résolution DPI utilisée).
    """

    inches: float
    mm: float
    pixels: int


@dataclass(frozen=True)
class InteriorDimensions:
    """
    Dimensions calculées pour une page intérieure du livre.

    Attributes:
        trim_size: Format de trim utilisé.
        width_px: Largeur en pixels (avec bleed si applicable).
        height_px: Hauteur en pixels (avec bleed si applicable).
        dpi: Résolution utilisée pour le calcul.
        bleed_applied: Indique si le fond perdu a été ajouté.
    """

    trim_size: TrimSize
    width_px: int
    height_px: int
    dpi: int
    bleed_applied: bool


@dataclass(frozen=True)
class CoverDimensions:
    """
    Dimensions complètes calculées pour une couverture KDP
    (4e de couverture + dos + 1re de couverture, fond perdu inclus).

    Attributes:
        trim_size: Format de trim utilisé pour une page.
        page_count: Nombre de pages du livre.
        spine: Épaisseur du dos calculée.
        total_width_in: Largeur totale de la couverture, en pouces.
        total_height_in: Hauteur totale de la couverture, en pouces.
        total_width_px: Largeur totale de la couverture, en pixels.
        total_height_px: Hauteur totale de la couverture, en pixels.
        bleed_in: Fond perdu appliqué de chaque côté, en pouces.
        dpi: Résolution utilisée pour le calcul.
    """

    trim_size: TrimSize
    page_count: int
    spine: SpineWidth
    total_width_in: float
    total_height_in: float
    total_width_px: int
    total_height_px: int
    bleed_in: float
    dpi: int


# ==============================================================================
# Calculateur KDP
# ==============================================================================

class KDPCalculator:
    """
    Encapsule l'ensemble des calculs nécessaires à la préparation d'un
    livre pour Amazon KDP : dimensions d'intérieur, épaisseur de dos,
    dimensions complètes de couverture.
    """

    def __init__(self, dpi: int = DEFAULT_DPI) -> None:
        """
        Args:
            dpi: Résolution par défaut utilisée pour les calculs pixel.
        """
        self.dpi = dpi

    # -------------------------------------------------------------------
    # Épaisseur du dos
    # -------------------------------------------------------------------

    def calculate_spine_width(self, page_count: int, paper_type: str) -> SpineWidth:
        """
        Calcule l'épaisseur du dos (spine width) en fonction du nombre de
        pages et du type de papier utilisé.

        Formule KDP : épaisseur_dos = nombre_de_pages * épaisseur_feuille

        Args:
            page_count: Nombre total de pages du livre.
            paper_type: Type de papier (voir constants.PaperType).

        Returns:
            SpineWidth: épaisseur calculée en pouces, mm et pixels.

        Raises:
            CalculationError: si les paramètres sont invalides.
        """
        _validate_or_raise(validate_page_count(page_count))
        _validate_or_raise(validate_paper_type(paper_type))

        thickness_per_page = PAPER_THICKNESS_INCHES[paper_type]
        spine_inches = page_count * thickness_per_page

        return SpineWidth(
            inches=spine_inches,
            mm=inches_to_mm(spine_inches),
            pixels=inches_to_pixels(spine_inches, self.dpi),
        )

    # -------------------------------------------------------------------
    # Dimensions intérieures
    # -------------------------------------------------------------------

    def calculate_interior_dimensions(
        self,
        trim_size_key: str,
        apply_bleed: bool = False,
    ) -> InteriorDimensions:
        """
        Calcule les dimensions en pixels d'une page intérieure pour un
        format de trim donné.

        Args:
            trim_size_key: Clé du format de trim (ex: "6x9").
            apply_bleed: True si les pages doivent inclure du fond perdu
                (généralement uniquement pour les livres avec illustrations
                pleine page).

        Returns:
            InteriorDimensions: dimensions calculées.

        Raises:
            CalculationError: si le format de trim est invalide.
        """
        _validate_or_raise(validate_trim_size_key(trim_size_key))
        trim_size = KDP_TRIM_SIZES[trim_size_key]

        bleed = DEFAULT_BLEED_INCHES if apply_bleed else 0.0
        width_in = trim_size.width_in + bleed
        height_in = trim_size.height_in + (bleed * 2)

        return InteriorDimensions(
            trim_size=trim_size,
            width_px=inches_to_pixels(width_in, self.dpi),
            height_px=inches_to_pixels(height_in, self.dpi),
            dpi=self.dpi,
            bleed_applied=apply_bleed,
        )

    # -------------------------------------------------------------------
    # Dimensions de couverture complète
    # -------------------------------------------------------------------

    def calculate_cover_dimensions(
        self,
        trim_size_key: str,
        page_count: int,
        paper_type: str,
        bleed_in: float = DEFAULT_BLEED_INCHES,
    ) -> CoverDimensions:
        """
        Calcule les dimensions complètes d'une couverture KDP :
        (largeur_4e_couv + largeur_dos + largeur_1re_couv) x hauteur,
        fond perdu inclus sur les 4 côtés.

        Formule KDP :
            largeur_totale = (largeur_trim * 2) + largeur_dos + (bleed * 2)
            hauteur_totale = hauteur_trim + (bleed * 2)

        Args:
            trim_size_key: Clé du format de trim (ex: "6x9").
            page_count: Nombre total de pages du livre.
            paper_type: Type de papier utilisé pour l'intérieur.
            bleed_in: Fond perdu à appliquer de chaque côté, en pouces.

        Returns:
            CoverDimensions: dimensions complètes calculées.

        Raises:
            CalculationError: si l'un des paramètres est invalide.
        """
        _validate_or_raise(validate_trim_size_key(trim_size_key))
        trim_size = KDP_TRIM_SIZES[trim_size_key]

        spine = self.calculate_spine_width(page_count, paper_type)

        total_width_in = (trim_size.width_in * 2) + spine.inches + (bleed_in * 2)
        total_height_in = trim_size.height_in + (bleed_in * 2)

        return CoverDimensions(
            trim_size=trim_size,
            page_count=page_count,
            spine=spine,
            total_width_in=total_width_in,
            total_height_in=total_height_in,
            total_width_px=inches_to_pixels(total_width_in, self.dpi),
            total_height_px=inches_to_pixels(total_height_in, self.dpi),
            bleed_in=bleed_in,
            dpi=self.dpi,
        )
