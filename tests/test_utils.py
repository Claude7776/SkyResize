"""
test_utils.py
=============

Tests unitaires du module `src.utils` : formatage, fichiers uniques,
hashing, chronométrage.
"""

from __future__ import annotations

import time
from pathlib import Path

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
