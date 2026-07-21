"""
test_validators.py
===================

Tests unitaires du module `src.validators` : validation de fichiers
(image, PDF) et de paramètres métier (trim size, papier, nombre de pages).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from src.validators import (
    ValidationError,
    validate_file_exists,
    validate_file_extension,
    validate_file_not_empty,
    validate_image_file,
    validate_input_file,
    validate_output_directory,
    validate_page_count,
    validate_paper_type,
    validate_pdf_file,
    validate_trim_size_key,
)


# ==============================================================================
# Fixtures
# ==============================================================================

@pytest.fixture
def sample_png(tmp_path: Path) -> Path:
    """Crée une image PNG valide temporaire pour les tests."""
    file_path = tmp_path / "sample.png"
    image = Image.new("RGB", (300, 300), color="blue")
    image.save(file_path, dpi=(300, 300))
    return file_path


@pytest.fixture
def empty_file(tmp_path: Path) -> Path:
    """Crée un fichier vide (0 octet) pour les tests."""
    file_path = tmp_path / "empty.png"
    file_path.touch()
    return file_path


@pytest.fixture
def corrupted_image(tmp_path: Path) -> Path:
    """Crée un faux fichier image (contenu texte, extension .png)."""
    file_path = tmp_path / "corrupted.png"
    file_path.write_text("ceci n'est pas une image")
    return file_path


# ==============================================================================
# validate_file_exists
# ==============================================================================

class TestValidateFileExists:
    def test_existing_file_is_valid(self, sample_png: Path) -> None:
        result = validate_file_exists(sample_png)
        assert result.is_valid

    def test_missing_file_is_invalid(self, tmp_path: Path) -> None:
        result = validate_file_exists(tmp_path / "does_not_exist.png")
        assert not result.is_valid
        assert len(result.errors) == 1

    def test_directory_is_invalid(self, tmp_path: Path) -> None:
        result = validate_file_exists(tmp_path)
        assert not result.is_valid


# ==============================================================================
# validate_file_extension
# ==============================================================================

class TestValidateFileExtension:
    def test_allowed_extension_is_valid(self, sample_png: Path) -> None:
        result = validate_file_extension(sample_png, (".png",))
        assert result.is_valid

    def test_disallowed_extension_is_invalid(self, sample_png: Path) -> None:
        result = validate_file_extension(sample_png, (".pdf",))
        assert not result.is_valid


# ==============================================================================
# validate_file_not_empty
# ==============================================================================

class TestValidateFileNotEmpty:
    def test_non_empty_file_is_valid(self, sample_png: Path) -> None:
        result = validate_file_not_empty(sample_png)
        assert result.is_valid

    def test_empty_file_is_invalid(self, empty_file: Path) -> None:
        result = validate_file_not_empty(empty_file)
        assert not result.is_valid


# ==============================================================================
# validate_image_file
# ==============================================================================

class TestValidateImageFile:
    def test_valid_png_passes(self, sample_png: Path) -> None:
        result = validate_image_file(sample_png)
        assert result.is_valid

    def test_corrupted_image_fails(self, corrupted_image: Path) -> None:
        result = validate_image_file(corrupted_image)
        assert not result.is_valid

    def test_missing_file_fails(self, tmp_path: Path) -> None:
        result = validate_image_file(tmp_path / "missing.png")
        assert not result.is_valid


# ==============================================================================
# validate_input_file (dispatch automatique)
# ==============================================================================

class TestValidateInputFile:
    def test_dispatches_to_image_validation(self, sample_png: Path) -> None:
        result = validate_input_file(sample_png)
        assert result.is_valid

    def test_unknown_extension_is_invalid(self, tmp_path: Path) -> None:
        file_path = tmp_path / "file.docx"
        file_path.write_text("dummy")
        result = validate_input_file(file_path)
        assert not result.is_valid


# ==============================================================================
# Paramètres métier KDP
# ==============================================================================

class TestValidateTrimSizeKey:
    def test_known_trim_size_is_valid(self) -> None:
        assert validate_trim_size_key("6x9").is_valid

    def test_unknown_trim_size_is_invalid(self) -> None:
        assert not validate_trim_size_key("42x42").is_valid


class TestValidatePaperType:
    def test_known_paper_type_is_valid(self) -> None:
        assert validate_paper_type("white").is_valid

    def test_unknown_paper_type_is_invalid(self) -> None:
        assert not validate_paper_type("gold_plated").is_valid


class TestValidatePageCount:
    def test_valid_page_count(self) -> None:
        assert validate_page_count(150).is_valid

    def test_too_few_pages_is_invalid(self) -> None:
        assert not validate_page_count(10).is_valid

    def test_too_many_pages_bw_is_invalid(self) -> None:
        assert not validate_page_count(900, is_color=False).is_valid

    def test_too_many_pages_color_is_invalid(self) -> None:
        assert not validate_page_count(600, is_color=True).is_valid

    def test_minimum_boundary_is_valid(self) -> None:
        assert validate_page_count(24).is_valid


# ==============================================================================
# validate_output_directory
# ==============================================================================

class TestValidateOutputDirectory:
    def test_writable_directory_is_valid(self, tmp_path: Path) -> None:
        target = tmp_path / "exports"
        result = validate_output_directory(target)
        assert result.is_valid
        assert target.exists()


# ==============================================================================
# validate_pdf_file
# ==============================================================================

class TestValidatePdfFile:
    def test_valid_pdf_passes(self, tmp_path: Path) -> None:
        """Crée un PDF minimal valide pour le test."""
        pdf_path = tmp_path / "valid.pdf"
        # Contenu PDF minimal
        pdf_content = (
            b"%PDF-1.4\n"
            b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
            b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
            b"3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R>>endobj\n"
            b"xref\n0 4\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \ntrailer<</Size 4/Root 1 0 R>>\n"
            b"startxref\n190\n%%EOF"
        )
        pdf_path.write_bytes(pdf_content)
        result = validate_pdf_file(pdf_path)
        assert result.is_valid

    def test_empty_pdf_fails(self, tmp_path: Path) -> None:
        pdf_path = tmp_path / "empty.pdf"
        pdf_path.touch()
        result = validate_pdf_file(pdf_path)
        assert not result.is_valid

    def test_pdf_wrong_extension_fails(self, tmp_path: Path) -> None:
        result = validate_file_extension(tmp_path / "doc.txt", (".pdf",))
        assert not result.is_valid


# ==============================================================================
# ValidationResult.raise_if_invalid
# ==============================================================================

class TestValidationResultRaise:
    def test_raises_on_invalid_result(self, tmp_path: Path) -> None:
        result = validate_file_exists(tmp_path / "nope.png")
        with pytest.raises(ValidationError):
            result.raise_if_invalid()

    def test_does_not_raise_on_valid_result(self, sample_png: Path) -> None:
        result = validate_file_exists(sample_png)
        result.raise_if_invalid()  # ne doit lever aucune exception
