"""
test_converter.py
==================

Tests unitaires du module `src.converter`, orchestrant calculator et
imagemagick pour produire des fichiers aux dimensions KDP exactes.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from src.converter import ConversionError, FileConverter
from src.imagemagick import ImageMagickWrapper

pytestmark = pytest.mark.skipif(
    not ImageMagickWrapper.is_available(),
    reason="ImageMagick n'est pas installé sur cette machine.",
)


@pytest.fixture
def sample_image(tmp_path: Path) -> Path:
    """Crée une image PNG source de test."""
    file_path = tmp_path / "cover_source.png"
    Image.new("RGB", (1200, 900), color="green").save(file_path)
    return file_path


@pytest.fixture
def sample_pdf(tmp_path: Path) -> Path:
    """Crée un PDF minimal de test."""
    pdf_path = tmp_path / "source.pdf"
    # Contenu PDF minimal valide 1 page
    pdf_content = (
        b"%PDF-1.4\n"
        b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
        b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
        b"3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R>>endobj\n"
        b"xref\n0 4\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \ntrailer<</Size 4/Root 1 0 R>>\n"
        b"startxref\n190\n%%EOF"
    )
    pdf_path.write_bytes(pdf_content)
    return pdf_path


@pytest.fixture
def converter() -> FileConverter:
    """Fournit une instance de FileConverter prête à l'emploi."""
    return FileConverter(dpi=300)


class TestResizeInteriorToKdp:
    def test_produces_exact_kdp_dimensions(
        self, converter: FileConverter, sample_image: Path, tmp_path: Path
    ) -> None:
        output = tmp_path / "interior.png"
        result = converter.resize_interior_to_kdp(sample_image, output, "6x9")

        assert result.output_path.exists()
        assert result.width_px == 1800  # 6in * 300dpi
        assert result.height_px == 2700  # 9in * 300dpi

    def test_with_bleed_is_larger(
        self, converter: FileConverter, sample_image: Path, tmp_path: Path
    ) -> None:
        output_no_bleed = tmp_path / "no_bleed.png"
        output_bleed = tmp_path / "bleed.png"

        result_no_bleed = converter.resize_interior_to_kdp(sample_image, output_no_bleed, "6x9")
        result_bleed = converter.resize_interior_to_kdp(
            sample_image, output_bleed, "6x9", apply_bleed=True
        )

        assert result_bleed.width_px > result_no_bleed.width_px

    def test_invalid_source_raises_conversion_error(
        self, converter: FileConverter, tmp_path: Path
    ) -> None:
        with pytest.raises(ConversionError):
            converter.resize_interior_to_kdp(
                tmp_path / "missing.png", tmp_path / "out.png", "6x9"
            )


class TestResizeCoverToKdp:
    def test_produces_dimensions_including_spine(
        self, converter: FileConverter, sample_image: Path, tmp_path: Path
    ) -> None:
        output = tmp_path / "cover.png"
        result = converter.resize_cover_to_kdp(
            sample_image, output, "6x9", page_count=300, paper_type="white"
        )

        assert result.output_path.exists()
        # Largeur > 2x largeur trim seule (car dos + bleed ajoutés)
        assert result.width_px > 1800 * 2 - 100

    def test_more_pages_produces_wider_cover(
        self, converter: FileConverter, sample_image: Path, tmp_path: Path
    ) -> None:
        thin = converter.resize_cover_to_kdp(
            sample_image, tmp_path / "thin.png", "6x9", 50, "white"
        )
        thick = converter.resize_cover_to_kdp(
            sample_image, tmp_path / "thick.png", "6x9", 500, "white"
        )
        assert thick.width_px > thin.width_px


class TestPdfToImages:
    def test_converts_single_page_pdf(
        self, converter: FileConverter, sample_image: Path, tmp_path: Path
    ) -> None:
        pdf_path = tmp_path / "book.pdf"
        converter.imagemagick.images_to_pdf([sample_image], pdf_path, dpi=300)

        result = converter.pdf_to_images(pdf_path, tmp_path / "pages")
        assert result.output_path.exists()


class TestImagesToPdf:
    def test_assembles_images_into_pdf(
        self, converter: FileConverter, sample_image: Path, tmp_path: Path
    ) -> None:
        output_pdf = tmp_path / "assembled.pdf"
        result = converter.images_to_pdf([sample_image], output_pdf)

        assert result.output_path.exists()
        assert result.output_path.suffix == ".pdf"

    def test_invalid_image_raises(
        self, converter: FileConverter, tmp_path: Path
    ) -> None:
        with pytest.raises(ConversionError):
            converter.images_to_pdf([tmp_path / "missing.png"], tmp_path / "out.pdf")


class TestResizeCoverCustomBleed:
    def test_custom_bleed_produces_wider_cover(
        self, converter: FileConverter, sample_image: Path, tmp_path: Path
    ) -> None:
        """Un fond perdu plus grand produit une couverture plus large."""
        from src.constants import DEFAULT_BLEED_INCHES

        normal = converter.resize_cover_to_kdp(
            sample_image, tmp_path / "normal.png",
            "6x9", page_count=100, paper_type="white",
            bleed_in=DEFAULT_BLEED_INCHES,
        )
        wide = converter.resize_cover_to_kdp(
            sample_image, tmp_path / "wide.png",
            "6x9", page_count=100, paper_type="white",
            bleed_in=DEFAULT_BLEED_INCHES * 2,
        )
        assert wide.width_px > normal.width_px
        assert wide.height_px > normal.height_px


class TestResizePdf:
    def test_resize_pdf_produces_output(
        self, converter: FileConverter, sample_image: Path, sample_pdf: Path, tmp_path: Path
    ) -> None:
        output_pdf = tmp_path / "resized.pdf"
        result = converter.resize_interior_to_kdp(sample_pdf, output_pdf, "6x9")
        assert result.output_path.exists()
        assert result.output_path.suffix == ".pdf"
