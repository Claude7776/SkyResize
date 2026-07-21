"""
test_cli.py
===========

Tests unitaires du module `src.cli` : construction du parseur et
comportement de bout en bout des principales commandes, via `main()`.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from src.cli import build_parser, main
from src.imagemagick import ImageMagickWrapper

pytestmark_im = pytest.mark.skipif(
    not ImageMagickWrapper.is_available(),
    reason="ImageMagick n'est pas installé sur cette machine.",
)


@pytest.fixture
def sample_png(tmp_path: Path) -> Path:
    """Crée une image PNG de test."""
    file_path = tmp_path / "sample.png"
    Image.new("RGB", (600, 400), color="orange").save(file_path, dpi=(300, 300))
    return file_path


class TestBuildParser:
    def test_parser_has_all_subcommands(self) -> None:
        parser = build_parser()
        subcommands = {
            action.dest: action.choices
            for action in parser._subparsers._group_actions  # type: ignore[attr-defined]
        }
        choices = list(subcommands.values())[0]
        expected = {"resize", "info", "calculate", "validate", "export", "version", "doctor"}
        assert expected.issubset(set(choices))


class TestMainVersion:
    def test_version_command_returns_zero(self, capsys: pytest.CaptureFixture) -> None:
        exit_code = main(["version"])
        captured = capsys.readouterr()
        assert exit_code == 0
        assert "SkyResize" in captured.out


class TestMainDoctor:
    def test_doctor_command_returns_zero(self, capsys: pytest.CaptureFixture) -> None:
        exit_code = main(["doctor"])
        captured = capsys.readouterr()
        assert exit_code == 0
        assert "Diagnostic" in captured.out


class TestMainCalculate:
    def test_calculate_command_returns_zero(self, capsys: pytest.CaptureFixture) -> None:
        exit_code = main(["calculate", "--trim", "6x9", "--pages", "150", "--paper", "white"])
        captured = capsys.readouterr()
        assert exit_code == 0
        assert "Dos (spine)" in captured.out

    def test_calculate_invalid_trim_rejected_by_argparse(self) -> None:
        with pytest.raises(SystemExit):
            main(["calculate", "--trim", "invalid", "--pages", "150"])


class TestMainValidate:
    def test_validate_valid_file_returns_zero(
        self, sample_png: Path, capsys: pytest.CaptureFixture
    ) -> None:
        exit_code = main(["validate", "--input", str(sample_png)])
        captured = capsys.readouterr()
        assert exit_code == 0
        assert "valide" in captured.out.lower()

    def test_validate_missing_file_returns_one(self, tmp_path: Path) -> None:
        exit_code = main(["validate", "--input", str(tmp_path / "missing.png")])
        assert exit_code == 1


class TestMainResize:
    def test_resize_produces_output_file(self, sample_png: Path, tmp_path: Path) -> None:
        output = tmp_path / "resized.png"
        exit_code = main([
            "resize", "--input", str(sample_png), "--output", str(output), "--trim", "6x9",
        ])
        assert exit_code == 0
        assert output.exists()


class TestMainNoCommand:
    def test_no_command_prints_help_and_returns_zero(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        exit_code = main([])
        captured = capsys.readouterr()
        assert exit_code == 0
        assert "usage" in captured.out.lower()


class TestMainExport:
    def test_export_command_returns_zero(
        self, sample_png: Path, tmp_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        destination = tmp_path / "exports"
        exit_code = main([
            "export", "--input", str(sample_png), "--destination", str(destination),
        ])
        captured = capsys.readouterr()
        assert exit_code == 0
        assert "Export terminé" in captured.out


# ==============================================================================
# Tests supplémentaires : commandes supplémentaires
# ==============================================================================

class TestMainInfo:
    def test_info_command_returns_zero(
        self, sample_png: Path, capsys: pytest.CaptureFixture
    ) -> None:
        exit_code = main(["info", "--input", str(sample_png)])
        assert exit_code == 0

    def test_info_command_shows_dimensions(
        self, sample_png: Path, capsys: pytest.CaptureFixture
    ) -> None:
        main(["info", "--input", str(sample_png)])
        captured = capsys.readouterr()
        assert "Dimensions" in captured.out or "Fichier" in captured.out

    def test_info_missing_file_returns_one(self, tmp_path: Path) -> None:
        exit_code = main(["info", "--input", str(tmp_path / "missing.png")])
        assert exit_code == 1


class TestMainVerbose:
    def test_verbose_flag_does_not_crash(self) -> None:
        exit_code = main(["--verbose", "version"])
        assert exit_code == 0

    def test_verbose_with_command_succeeds(self, capsys: pytest.CaptureFixture) -> None:
        exit_code = main(["--verbose", "doctor"])
        captured = capsys.readouterr()
        assert exit_code == 0


class TestMainResizeCover:
    def test_resize_cover_produces_output(
        self, sample_png: Path, tmp_path: Path
    ) -> None:
        output = tmp_path / "cover.png"
        exit_code = main([
            "resize", "--input", str(sample_png), "--output", str(output),
            "--trim", "6x9", "--mode", "cover", "--pages", "100", "--paper", "white",
        ])
        assert exit_code == 0
        assert output.exists()
