"""
kdp_calculator.py — Moteur de calcul des dimensions Amazon KDP.

Port du module équivalent du projet SkyResize racine (src/calculator.py) :
conversions d'unités, calcul de l'épaisseur du dos (spine width), et calcul
des dimensions complètes de couverture (front + dos + back + fond perdu).

Toutes les formules sont basées sur les spécifications officielles Amazon
KDP pour l'impression à la demande. Ce module ne fait que du calcul — la
conversion réelle du fichier passe par
`src.converter.FileConverter.resize(input, output, width_px, height_px, dpi)`,
qui existe déjà et n'a pas besoin d'être dupliquée ici.
"""

from __future__ import annotations

from dataclasses import dataclass

from src.config import (
    DEFAULT_BLEED_INCHES,
    DEFAULT_DPI,
    KDP_TRIM_SIZES,
    MAX_PAGE_COUNT_BW,
    MAX_PAGE_COUNT_COLOR,
    MIN_PAGE_COUNT,
    PAPER_THICKNESS_INCHES,
    TrimSize,
)

INCH_TO_MM: float = 25.4
MM_TO_INCH: float = 1 / INCH_TO_MM


# ==============================================================================
# Exceptions
# ==============================================================================

class CalculationError(Exception):
    """Exception levée lorsqu'un calcul KDP ne peut pas être effectué."""


# ==============================================================================
# Validation
# ==============================================================================

def _validate_trim_size_key(trim_size_key: str) -> None:
    if trim_size_key not in KDP_TRIM_SIZES:
        available = ", ".join(sorted(KDP_TRIM_SIZES.keys()))
        raise CalculationError(
            f"Format de trim inconnu '{trim_size_key}'. Formats disponibles : {available}"
        )


def _validate_paper_type(paper_type: str) -> None:
    if paper_type not in PAPER_THICKNESS_INCHES:
        available = ", ".join(sorted(PAPER_THICKNESS_INCHES.keys()))
        raise CalculationError(
            f"Type de papier inconnu '{paper_type}'. Types disponibles : {available}"
        )


def _validate_page_count(page_count: int, is_color: bool = False) -> None:
    max_pages = MAX_PAGE_COUNT_COLOR if is_color else MAX_PAGE_COUNT_BW
    if page_count < MIN_PAGE_COUNT:
        raise CalculationError(
            f"Le nombre de pages ({page_count}) est inférieur au minimum KDP requis "
            f"({MIN_PAGE_COUNT})."
        )
    if page_count > max_pages:
        raise CalculationError(
            f"Le nombre de pages ({page_count}) dépasse le maximum KDP autorisé "
            f"({max_pages}) pour ce mode {'couleur' if is_color else 'noir & blanc'}."
        )


# ==============================================================================
# Conversions d'unités
# ==============================================================================

def inches_to_mm(inches: float) -> float:
    """Convertit des pouces en millimètres."""
    return inches * INCH_TO_MM


def inches_to_pixels(inches: float, dpi: int = DEFAULT_DPI) -> int:
    """Convertit des pouces en pixels pour une résolution (DPI) donnée."""
    return round(inches * dpi)


# ==============================================================================
# Structures de résultat
# ==============================================================================

@dataclass(frozen=True)
class SpineWidth:
    """Épaisseur calculée du dos (spine) d'un livre."""

    inches: float
    mm: float
    pixels: int


@dataclass(frozen=True)
class InteriorDimensions:
    """Dimensions calculées pour une page intérieure du livre."""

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
        self.dpi = dpi

    def calculate_spine_width(self, page_count: int, paper_type: str) -> SpineWidth:
        """
        Calcule l'épaisseur du dos (spine width).

        Formule KDP : épaisseur_dos = nombre_de_pages * épaisseur_feuille

        Raises:
            CalculationError: si les paramètres sont invalides.
        """
        _validate_page_count(page_count)
        _validate_paper_type(paper_type)

        thickness_per_page = PAPER_THICKNESS_INCHES[paper_type]
        spine_inches = page_count * thickness_per_page

        return SpineWidth(
            inches=spine_inches,
            mm=inches_to_mm(spine_inches),
            pixels=inches_to_pixels(spine_inches, self.dpi),
        )

    def calculate_interior_dimensions(
        self,
        trim_size_key: str,
        apply_bleed: bool = False,
    ) -> InteriorDimensions:
        """
        Calcule les dimensions en pixels d'une page intérieure pour un
        format de trim donné.

        Raises:
            CalculationError: si le format de trim est invalide.
        """
        _validate_trim_size_key(trim_size_key)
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

        Raises:
            CalculationError: si l'un des paramètres est invalide.
        """
        _validate_trim_size_key(trim_size_key)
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
