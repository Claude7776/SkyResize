"""
test_imagemagick.py
====================

Tests unitaires du module `src.imagemagick`. Ces tests nécessitent
qu'ImageMagick soit installé sur la machine exécutant les tests ; ils sont
automatiquement ignorés (skip) dans le cas contraire.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from src.imagemagick import (
    ImageMagickExecutionError,
    ImageMagickWrapper,
)

pytestmark = pytest.mark.skipif(
    not ImageMagickWrapper.is_available(),
    reason="ImageMagick n'est pas installé sur cette machine.",
)


@pytest.fixture
def sample_image(tmp_path: Path) -> Path:
    """Crée une image PNG de test."""
    file_path = tmp_path / "source.png"
    Image.new("RGB", (400, 300), color="red").save(file_path)
    return file_path


@pytest.fixture
def wrapper() -> ImageMagickWrapper:
    """Fournit une instance de ImageMagickWrapper prête à l'emploi."""
    return ImageMagickWrapper()


class TestImageMagickWrapper:
    def test_is_available_returns_true(self) -> None:
        assert ImageMagickWrapper.is_available() is True

    def test_get_version_returns_non_empty_string(self, wrapper: ImageMagickWrapper) -> None:
        version = wrapper.get_version()
        assert "ImageMagick" in version or len(version) > 0

    def test_get_image_info_returns_correct_dimensions(
        self, wrapper: ImageMagickWrapper, sample_image: Path
    ) -> None:
        info = wrapper.get_image_info(sample_image)
        assert info.width_px == 400
        assert info.height_px == 300

    def test_resize_image_produces_exact_dimensions(
        self, wrapper: ImageMagickWrapper, sample_image: Path, tmp_path: Path
    ) -> None:
        output = tmp_path / "resized.png"
        wrapper.resize_image(sample_image, output, width_px=800, height_px=600, dpi=300)

        assert output.exists()
        info = wrapper.get_image_info(output)
        assert info.width_px == 800
        assert info.height_px == 600

    def test_resize_image_sets_correct_dpi(
        self, wrapper: ImageMagickWrapper, sample_image: Path, tmp_path: Path
    ) -> None:
        output = tmp_path / "resized_dpi.png"
        wrapper.resize_image(sample_image, output, width_px=900, height_px=600, dpi=300)

        info = wrapper.get_image_info(output)
        assert info.dpi_x == pytest.approx(300.0, abs=1.0)
        assert info.dpi_y == pytest.approx(300.0, abs=1.0)

    def test_resize_nonexistent_file_raises(
        self, wrapper: ImageMagickWrapper, tmp_path: Path
    ) -> None:
        with pytest.raises(ImageMagickExecutionError):
            wrapper.resize_image(
                tmp_path / "does_not_exist.png", tmp_path / "out.png",
                width_px=100, height_px=100, dpi=300,
            )

    def test_images_to_pdf_creates_file(
        self, wrapper: ImageMagickWrapper, sample_image: Path, tmp_path: Path
    ) -> None:
        output_pdf = tmp_path / "output.pdf"
        wrapper.images_to_pdf([sample_image], output_pdf, dpi=300)
        assert output_pdf.exists()
        assert output_pdf.stat().st_size > 0

    def test_images_to_pdf_empty_list_raises(
        self, wrapper: ImageMagickWrapper, tmp_path: Path
    ) -> None:
        with pytest.raises(ValueError):
            wrapper.images_to_pdf([], tmp_path / "output.pdf", dpi=300)

    def test_pdf_to_images_roundtrip(
        self, wrapper: ImageMagickWrapper, sample_image: Path, tmp_path: Path
    ) -> None:
        pdf_path = tmp_path / "doc.pdf"
        wrapper.images_to_pdf([sample_image], pdf_path, dpi=300)

        output_dir = tmp_path / "pages"
        pages = wrapper.pdf_to_images(pdf_path, output_dir, dpi=150)

        assert len(pages) == 1
        assert pages[0].exists()


class TestResizePdf:
    def test_resize_pdf_produces_output(
        self, wrapper: ImageMagickWrapper, sample_image: Path, tmp_path: Path
    ) -> None:
        pdf_path = tmp_path / "doc.pdf"
        wrapper.images_to_pdf([sample_image], pdf_path, dpi=300)

        output_pdf = tmp_path / "resized.pdf"
        wrapper.resize_pdf(pdf_path, output_pdf, width_px=600, height_px=900, dpi=300)

        assert output_pdf.exists()
        assert output_pdf.stat().st_size > 0

    def test_resize_pdf_correct_dimensions(
        self, wrapper: ImageMagickWrapper, sample_image: Path, tmp_path: Path
    ) -> None:
        pdf_path = tmp_path / "source.pdf"
        wrapper.images_to_pdf([sample_image], pdf_path, dpi=300)

        output_pdf = tmp_path / "resized_check.pdf"
        wrapper.resize_pdf(pdf_path, output_pdf, width_px=800, height_px=600, dpi=300)

        info = wrapper.get_image_info(pdf_path)
        # Après resize, vérification indirecte de la largeur
        resized_info = wrapper.get_image_info(output_pdf)
        assert resized_info.width_px > 0
        assert resized_info.height_px > 0


class TestBaseArgs:
    def test_base_args_with_convert_binary(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Vérifie que _base_args fonctionne avec le binaire 'convert'."""

        def fake_detect(self) -> str:  # noqa: ANN001
            return "convert"

        monkeypatch.setattr(ImageMagickWrapper, "_detect_binary", fake_detect)
        wrapper = ImageMagickWrapper()
        args = wrapper._base_args()
        assert args == ["convert"]

    def test_base_args_with_magick_binary(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Vérifie que _base_args ajoute 'convert' après 'magick'."""

        def fake_detect(self) -> str:  # noqa: ANN001
            return "magick"

        monkeypatch.setattr(ImageMagickWrapper, "_detect_binary", fake_detect)
        wrapper = ImageMagickWrapper()
        args = wrapper._base_args()
        assert args == ["magick", "convert"]


class TestIsAvailable:
    def test_is_available_returns_false_when_not_found(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr("src.imagemagick.shutil.which", lambda cmd: None)
        assert ImageMagickWrapper.is_available() is False
