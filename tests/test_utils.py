"""
test_utils.py
=============

Tests unitaires du module `src.utils` : formatage, fichiers uniques,
hashing, chronométrage.
"""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from src.utils import (
    ensure_directory,
    format_bytes,
    generate_unique_filename,
    get_file_hash,
    round_half_up,
    safe_stem,
    timer,
)


class TestFormatBytes:
    def test_bytes(self) -> None:
        assert format_bytes(500) == "500.00 o"

    def test_kilobytes(self) -> None:
        assert format_bytes(2048) == "2.00 Ko"

    def test_megabytes(self) -> None:
        assert format_bytes(5 * 1024 * 1024) == "5.00 Mo"


class TestEnsureDirectory:
    def test_creates_directory(self, tmp_path: Path) -> None:
        target = tmp_path / "a" / "b" / "c"
        result = ensure_directory(target)
        assert result.exists()
        assert result.is_dir()

    def test_idempotent_on_existing_directory(self, tmp_path: Path) -> None:
        ensure_directory(tmp_path)
        ensure_directory(tmp_path)  # ne doit pas lever d'exception


class TestGenerateUniqueFilename:
    def test_contains_base_name_and_extension(self) -> None:
        filename = generate_unique_filename("cover", ".png")
        assert filename.startswith("cover_")
        assert filename.endswith(".png")

    def test_two_calls_produce_different_names(self) -> None:
        name1 = generate_unique_filename("cover", "png")
        name2 = generate_unique_filename("cover", "png")
        assert name1 != name2

    def test_extension_without_dot_is_normalized(self) -> None:
        filename = generate_unique_filename("cover", "png")
        assert filename.endswith(".png")


class TestGetFileHash:
    def test_same_content_same_hash(self, tmp_path: Path) -> None:
        file1 = tmp_path / "a.txt"
        file2 = tmp_path / "b.txt"
        file1.write_text("hello world")
        file2.write_text("hello world")
        assert get_file_hash(file1) == get_file_hash(file2)

    def test_different_content_different_hash(self, tmp_path: Path) -> None:
        file1 = tmp_path / "a.txt"
        file2 = tmp_path / "b.txt"
        file1.write_text("hello world")
        file2.write_text("goodbye world")
        assert get_file_hash(file1) != get_file_hash(file2)


class TestSafeStem:
    def test_alphanumeric_name_unchanged(self, tmp_path: Path) -> None:
        assert safe_stem(tmp_path / "cover123.png") == "cover123"

    def test_special_characters_replaced(self, tmp_path: Path) -> None:
        result = safe_stem(tmp_path / "my cover@final!.png")
        assert " " not in result
        assert "@" not in result
        assert "!" not in result


class TestTimer:
    def test_timer_does_not_raise(self) -> None:
        with timer("test operation"):
            time.sleep(0.01)


class TestRoundHalfUp:
    def test_rounds_up_on_half(self) -> None:
        assert round_half_up(2.345, 2) == 2.35

    def test_rounds_normally(self) -> None:
        assert round_half_up(2.341, 2) == 2.34

    def test_rounds_negative_values(self) -> None:
        assert round_half_up(-2.345, 2) == -2.34

    def test_rounds_zero(self) -> None:
        assert round_half_up(0.0, 2) == 0.0

    def test_rounds_with_zero_decimals(self) -> None:
        assert round_half_up(2.5, 0) == 3.0


class TestFormatBytesEdgeCases:
    def test_zero_bytes(self) -> None:
        assert format_bytes(0) == "0.00 o"

    def test_exact_kilobyte(self) -> None:
        assert format_bytes(1024) == "1.00 Ko"

    def test_exact_megabyte(self) -> None:
        assert format_bytes(1024 * 1024) == "1.00 Mo"

    def test_exact_gigabyte(self) -> None:
        assert format_bytes(1024 * 1024 * 1024) == "1.00 Go"

    def test_terabyte(self) -> None:
        # 2 To en octets
        val = 2 * 1024 * 1024 * 1024 * 1024
        assert format_bytes(val) == "2.00 To"

    def test_negative_bytes(self) -> None:
        # La fonction ne gère pas les négatifs explicitement, mais ne doit
        # pas planter pour autant.
        result = format_bytes(-100)
        assert isinstance(result, str)


class TestGenerateUniqueFilenameEdgeCases:
    def test_extension_without_dot_and_with_dot_same(self) -> None:
        name1 = generate_unique_filename("test", "pdf")
        name2 = generate_unique_filename("test", ".pdf")
        # Les deux doivent produire un nom se terminant par ".pdf"
        assert name1.endswith(".pdf")
        assert name2.endswith(".pdf")

    def test_empty_base_name(self) -> None:
        # Doit gérer un nom de base vide
        filename = generate_unique_filename("", "png")
        assert filename.startswith("_")
        assert filename.endswith(".png")


class TestTimerContextManager:
    def test_timer_measures_elapsed_time(self) -> None:
        import time
        with timer("test_elapsed"):
            time.sleep(0.05)
        # Le test passe si le context manager ne lève pas d'exception

    def test_timer_raises_on_exception_in_block(self) -> None:
        with pytest.raises(ValueError):
            with timer("test_exception"):
                raise ValueError("erreur dans le bloc chronométré")

    def test_timer_works_with_no_label(self) -> None:
        with timer():
            pass  # Doit fonctionner sans label
