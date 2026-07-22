"""
test_kdp_calculator.py
=======================

Tests unitaires du module `src.kdp_calculator` : conversions d'unités,
calcul de l'épaisseur du dos, dimensions intérieures et de couverture KDP.

Les valeurs de référence sont croisées avec le module équivalent du projet
SkyResize racine (src/calculator.py), dont ce module est un portage.
"""

from __future__ import annotations

import pytest

from src.config import PaperType
from src.kdp_calculator import CalculationError, KDPCalculator, inches_to_mm, inches_to_pixels


# ==============================================================================
# Conversions d'unités
# ==============================================================================

class TestUnitConversions:
    """Tests des fonctions de conversion pouces/mm/pixels."""

    def test_inches_to_mm(self) -> None:
        assert inches_to_mm(1.0) == pytest.approx(25.4)

    def test_inches_to_pixels_default_dpi(self) -> None:
        assert inches_to_pixels(1.0, dpi=300) == 300

    def test_inches_to_pixels_rounds(self) -> None:
        assert inches_to_pixels(6.14, dpi=300) == round(6.14 * 300)


# ==============================================================================
# Épaisseur du dos (spine)
# ==============================================================================

class TestSpineWidth:
    """Tests du calcul de l'épaisseur du dos."""

    def test_spine_width_white_paper(self) -> None:
        calc = KDPCalculator(dpi=300)
        spine = calc.calculate_spine_width(page_count=300, paper_type=PaperType.WHITE)
        assert spine.inches == pytest.approx(300 * 0.002252, rel=1e-6)
        assert spine.pixels > 0

    def test_spine_width_cream_paper_thicker_than_white(self) -> None:
        calc = KDPCalculator(dpi=300)
        white_spine = calc.calculate_spine_width(100, PaperType.WHITE)
        cream_spine = calc.calculate_spine_width(100, PaperType.CREAM)
        assert cream_spine.inches > white_spine.inches

    def test_spine_width_invalid_page_count_too_low_raises(self) -> None:
        calc = KDPCalculator()
        with pytest.raises(CalculationError):
            calc.calculate_spine_width(page_count=5, paper_type=PaperType.WHITE)

    def test_spine_width_invalid_page_count_too_high_raises(self) -> None:
        calc = KDPCalculator()
        with pytest.raises(CalculationError):
            calc.calculate_spine_width(page_count=10000, paper_type=PaperType.WHITE)

    def test_spine_width_invalid_paper_type_raises(self) -> None:
        calc = KDPCalculator()
        with pytest.raises(CalculationError):
            calc.calculate_spine_width(page_count=100, paper_type="invalid_paper")

    def test_spine_width_scales_with_page_count(self) -> None:
        calc = KDPCalculator()
        spine_100 = calc.calculate_spine_width(100, PaperType.WHITE)
        spine_200 = calc.calculate_spine_width(200, PaperType.WHITE)
        assert spine_200.inches == pytest.approx(spine_100.inches * 2, rel=1e-6)


# ==============================================================================
# Dimensions intérieures
# ==============================================================================

class TestInteriorDimensions:
    """Tests du calcul des dimensions de page intérieure."""

    def test_interior_dimensions_6x9_no_bleed(self) -> None:
        calc = KDPCalculator(dpi=300)
        interior = calc.calculate_interior_dimensions("6x9", apply_bleed=False)
        assert interior.width_px == 1800
        assert interior.height_px == 2700

    def test_interior_dimensions_with_bleed_larger(self) -> None:
        calc = KDPCalculator(dpi=300)
        no_bleed = calc.calculate_interior_dimensions("6x9", apply_bleed=False)
        with_bleed = calc.calculate_interior_dimensions("6x9", apply_bleed=True)
        assert with_bleed.width_px > no_bleed.width_px
        assert with_bleed.height_px > no_bleed.height_px

    def test_interior_dimensions_invalid_trim_raises(self) -> None:
        calc = KDPCalculator()
        with pytest.raises(CalculationError):
            calc.calculate_interior_dimensions("invalid_trim")


# ==============================================================================
# Dimensions de couverture
# ==============================================================================

class TestCoverDimensions:
    """Tests du calcul des dimensions de couverture complète."""

    def test_cover_dimensions_includes_spine(self) -> None:
        calc = KDPCalculator(dpi=300)
        cover = calc.calculate_cover_dimensions("6x9", page_count=300, paper_type=PaperType.WHITE)
        # largeur totale = (2 * largeur_trim) + dos + (2 * bleed)
        expected_width = (6.0 * 2) + cover.spine.inches + (0.125 * 2)
        assert cover.total_width_in == pytest.approx(expected_width, rel=1e-6)

    def test_cover_dimensions_height_includes_bleed(self) -> None:
        calc = KDPCalculator(dpi=300)
        cover = calc.calculate_cover_dimensions("6x9", page_count=100, paper_type=PaperType.WHITE)
        expected_height = 9.0 + (0.125 * 2)
        assert cover.total_height_in == pytest.approx(expected_height, rel=1e-6)

    def test_cover_dimensions_more_pages_wider_cover(self) -> None:
        calc = KDPCalculator(dpi=300)
        cover_thin = calc.calculate_cover_dimensions("6x9", 50, PaperType.WHITE)
        cover_thick = calc.calculate_cover_dimensions("6x9", 500, PaperType.WHITE)
        assert cover_thick.total_width_in > cover_thin.total_width_in

    def test_cover_dimensions_custom_bleed(self) -> None:
        calc = KDPCalculator(dpi=300)
        cover = calc.calculate_cover_dimensions(
            "6x9", page_count=100, paper_type=PaperType.WHITE, bleed_in=0.25
        )
        assert cover.bleed_in == 0.25

    def test_cover_dimensions_invalid_trim_raises(self) -> None:
        calc = KDPCalculator()
        with pytest.raises(CalculationError):
            calc.calculate_cover_dimensions("invalid_trim", 100, PaperType.WHITE)

    def test_cover_dimensions_matches_root_reference_values(self) -> None:
        """Valeurs croisées avec src/calculator.py (projet racine) pour les
        mêmes paramètres — garantit un portage fidèle des formules KDP."""
        calc = KDPCalculator(dpi=300)
        cover = calc.calculate_cover_dimensions("6x9", 300, PaperType.WHITE)
        assert cover.spine.inches == pytest.approx(0.6756, rel=1e-3)
        assert cover.total_width_px == 3878
        assert cover.total_height_px == 2775
