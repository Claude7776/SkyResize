"""
test_exporter.py
=================

Tests unitaires du module `src.exporter` : export simple, export multiple,
gestion des collisions de noms.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.exporter import ExportError, ExportManager


@pytest.fixture
def source_file(tmp_path: Path) -> Path:
    """Crée un fichier source de test à exporter."""
    file_path = tmp_path / "source.txt"
    file_path.write_text("contenu de test")
    return file_path


class TestExportFile:
    def test_exports_file_successfully(self, source_file: Path, tmp_path: Path) -> None:
        destination = tmp_path / "exports"
        manager = ExportManager(destination_dir=destination)

        exported = manager.export_file(source_file)

        assert exported.destination_path.exists()
        assert exported.destination_path.read_text() == "contenu de test"

    def test_missing_source_raises(self, tmp_path: Path) -> None:
        manager = ExportManager(destination_dir=tmp_path / "exports")
        with pytest.raises(ExportError):
            manager.export_file(tmp_path / "missing.txt")

    def test_custom_name_used(self, source_file: Path, tmp_path: Path) -> None:
        manager = ExportManager(destination_dir=tmp_path / "exports")
        exported = manager.export_file(source_file, new_name="renamed.txt")
        assert exported.destination_path.name == "renamed.txt"

    def test_collision_generates_unique_name(self, source_file: Path, tmp_path: Path) -> None:
        destination = tmp_path / "exports"
        manager = ExportManager(destination_dir=destination)

        first = manager.export_file(source_file)
        second = manager.export_file(source_file)

        assert first.destination_path != second.destination_path

    def test_overwrite_replaces_existing_file(self, source_file: Path, tmp_path: Path) -> None:
        destination = tmp_path / "exports"
        manager = ExportManager(destination_dir=destination)

        first = manager.export_file(source_file, overwrite=True)
        second = manager.export_file(source_file, overwrite=True)

        assert first.destination_path == second.destination_path


class TestExportMany:
    def test_exports_multiple_files(self, tmp_path: Path) -> None:
        file1 = tmp_path / "a.txt"
        file2 = tmp_path / "b.txt"
        file1.write_text("a")
        file2.write_text("b")

        manager = ExportManager(destination_dir=tmp_path / "exports")
        report = manager.export_many([file1, file2])

        assert report.file_count == 2
        assert report.total_size_bytes == file1.stat().st_size + file2.stat().st_size

    def test_partial_failure_still_exports_valid_files(self, tmp_path: Path) -> None:
        valid_file = tmp_path / "valid.txt"
        valid_file.write_text("ok")

        manager = ExportManager(destination_dir=tmp_path / "exports")
        report = manager.export_many([valid_file, tmp_path / "missing.txt"])

        assert report.file_count == 1

    def test_summary_contains_filenames(self, tmp_path: Path) -> None:
        file1 = tmp_path / "report.txt"
        file1.write_text("data")

        manager = ExportManager(destination_dir=tmp_path / "exports")
        report = manager.export_many([file1])

        assert "report.txt" in report.summary()


# ==============================================================================
# Tests supplémentaires
# ==============================================================================

class TestExportEmptyReport:
    def test_empty_report_properties(self) -> None:
        from src.exporter import ExportReport
        report = ExportReport()
        assert report.file_count == 0
        assert report.total_size_bytes == 0

    def test_empty_report_summary(self) -> None:
        from src.exporter import ExportReport
        report = ExportReport()
        summary = report.summary()
        assert "0 fichier" in summary


class TestExportFailure:
    def test_export_nonexistent_source_raises(self, tmp_path: Path) -> None:
        manager = ExportManager(destination_dir=tmp_path / "exports")
        with pytest.raises(ExportError):
            manager.export_file(tmp_path / "nonexistent.txt")
