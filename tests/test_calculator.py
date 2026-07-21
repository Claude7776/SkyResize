"""
test_calculator.py
===================

Tests unitaires du module `src.calculator` : conversions d'unités, calcul
de l'épaisseur du dos, dimensions intérieures et de couverture.
"""

from __future__ import annotations

import pytest

from src.calculator import CalculationError, KDPCalculator, inches_to_mm, inches_to_pixels, mm_to_inches, mm_to_pixels, pixels_to_inches, pixels_to_mm
from src.constants import PaperType, DEFAULT_DPI


# ==============================================================================
# Conversions d'unités
# ==============================================================================

class TestUnitConversions:
    """Tests des fonctions de conversion pouces/mm/pixels."""

    def test_inches_to_mm(self) -> None:
        assert inches_to_mm(1.0) == pytest.approx(25.4)

    def test_mm_to_inches(self) -> None:
        assert mm_to_inches(25.4) == pytest.approx(1.0)

    def test_inches_to_pixels_default_dpi(self) -> None:
        assert inches_to_pixels(1.0, dpi=300) == 300

    def test_mm_to_pixels(self) -> None:
        # 25.4mm = 1 pouce = 300px à 300 DPI
        assert mm_to_pixels(25.4, dpi=300) == 300

    def test_pixels_to_inches(self) -> None:
        assert pixels_to_inches(300, dpi=300) == pytest.approx(1.0)

    def test_pixels_to_mm(self) -> None:
        assert pixels_to_mm(300, dpi=300) == pytest.approx(25.4, rel=1e-3)

    def test_roundtrip_inches_pixels(self) -> None:
        original = 6.0
        pixels = inches_to_pixels(original, dpi=300)
        back = pixels_to_inches(pixels, dpi=300)
        assert back == pytest.approx(original, rel=1e-2)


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

    def test_spine_width_invalid_page_count_raises(self) -> None:
        calc = KDPCalculator()
        with pytest.raises(CalculationError):
            calc.calculate_spine_width(page_count=5, paper_type=PaperType.WHITE)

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


# ==============================================================================
# Tests supplémentaires : types de papier avancés
# ==============================================================================

class TestSpineWidthAdvanced:
    """Tests avancés du calcul du dos : COLOR, COLOR_PREMIUM, limites."""

    def test_spine_width_color_standard(self) -> None:
        calc = KDPCalculator(dpi=300)
        spine = calc.calculate_spine_width(page_count=200, paper_type=PaperType.COLOR)
        assert spine.inches == pytest.approx(200 * 0.002252, rel=1e-6)
        assert spine.pixels > 0

    def test_spine_width_color_premium(self) -> None:
        calc = KDPCalculator(dpi=300)
        spine = calc.calculate_spine_width(page_count=200, paper_type=PaperType.COLOR_PREMIUM)
        assert spine.inches == pytest.approx(200 * 0.002252, rel=1e-6)

    def test_spine_width_minimum_pages(self) -> None:
        calc = KDPCalculator(dpi=300)
        spine = calc.calculate_spine_width(page_count=24, paper_type=PaperType.WHITE)
        assert spine.pixels > 0

    def test_spine_width_maximum_pages_bw(self) -> None:
        calc = KDPCalculator(dpi=300)
        from src.constants import MAX_PAGE_COUNT_BW
        spine = calc.calculate_spine_width(page_count=MAX_PAGE_COUNT_BW, paper_type=PaperType.WHITE)
        assert spine.pixels > 0

    def test_spine_width_maximum_pages_color(self) -> None:
        calc = KDPCalculator(dpi=300)
        from src.constants import MAX_PAGE_COUNT_COLOR
        spine = calc.calculate_spine_width(page_count=MAX_PAGE_COUNT_COLOR, paper_type=PaperType.COLOR)
        assert spine.pixels > 0


# ==============================================================================
# Tests supplémentaires : DPI personnalisé
# ==============================================================================

class TestCustomDPI:
    """Tests des calculs avec des DPI non standard."""

    def test_interior_dimensions_custom_dpi(self) -> None:
        calc = KDPCalculator(dpi=72)
        interior = calc.calculate_interior_dimensions("6x9", apply_bleed=False)
        # 6in * 72dpi = 432px, 9in * 72dpi = 648px
        assert interior.width_px == 432
        assert interior.height_px == 648

    def test_interior_dimensions_high_dpi(self) -> None:
        calc = KDPCalculator(dpi=600)
        interior = calc.calculate_interior_dimensions("6x9", apply_bleed=False)
        # 6in * 600dpi = 3600px
        assert interior.width_px == 3600

    def test_cover_dimensions_custom_dpi(self) -> None:
        calc = KDPCalculator(dpi=150)
        cover = calc.calculate_cover_dimensions("6x9", page_count=100, paper_type=PaperType.WHITE)
        # 6in * 150dpi = 900px per trim side
        expected_min_width = (6.0 * 2) * 150  # sans dos ni bleed
        assert cover.total_width_px > expected_min_width
