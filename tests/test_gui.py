"""
test_gui.py
===========

Tests unitaires de l'interface graphique (`src.gui`), à l'aide de
`pytest-qt`. Ces tests s'exécutent en mode "offscreen" (voir conftest.py)
et ne nécessitent donc pas de serveur d'affichage.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image
from PySide6.QtCore import QMimeData, QUrl
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtCore import QPoint, Qt as QtCoreQt

from src.constants import KDP_TRIM_SIZES
from src.gui import ConversionWorker, DropZone, MainWindow, _build_stylesheet
from src.imagemagick import ImageMagickWrapper

pytestmark = pytest.mark.skipif(
    not ImageMagickWrapper.is_available(),
    reason="ImageMagick n'est pas installé sur cette machine.",
)


@pytest.fixture
def sample_png(tmp_path: Path) -> Path:
    """Crée une image PNG de test pour les scénarios GUI."""
    file_path = tmp_path / "cover.png"
    Image.new("RGB", (600, 400), color="purple").save(file_path, dpi=(300, 300))
    return file_path


# ==============================================================================
# Stylesheet
# ==============================================================================

class TestStylesheet:
    def test_stylesheet_is_non_empty(self) -> None:
        assert len(_build_stylesheet()) > 100

    def test_stylesheet_contains_theme_colors(self) -> None:
        stylesheet = _build_stylesheet()
        assert "#1e1e2e" in stylesheet  # background
        assert "#89b4fa" in stylesheet  # primary


# ==============================================================================
# MainWindow - construction
# ==============================================================================

class TestMainWindowConstruction:
    def test_window_title_contains_app_name(self, qtbot) -> None:  # noqa: ANN001
        window = MainWindow()
        qtbot.addWidget(window)
        assert "SkyResize" in window.windowTitle()

    def test_convert_button_disabled_initially(self, qtbot) -> None:  # noqa: ANN001
        window = MainWindow()
        qtbot.addWidget(window)
        assert window.convert_button.isEnabled() is False

    def test_trim_combo_contains_all_kdp_formats(self, qtbot) -> None:  # noqa: ANN001
        window = MainWindow()
        qtbot.addWidget(window)
        assert window.trim_combo.count() == len(KDP_TRIM_SIZES)

    def test_progress_bar_starts_at_zero(self, qtbot) -> None:  # noqa: ANN001
        window = MainWindow()
        qtbot.addWidget(window)
        assert window.progress_bar.value() == 0

    def test_default_mode_is_interior(self, qtbot) -> None:  # noqa: ANN001
        window = MainWindow()
        qtbot.addWidget(window)
        assert window.mode_combo.currentData() == "interior"


# ==============================================================================
# MainWindow - changement de mode
# ==============================================================================

class TestModeSwitching:
    def test_interior_mode_disables_cover_fields(self, qtbot) -> None:  # noqa: ANN001
        window = MainWindow()
        qtbot.addWidget(window)
        window.mode_combo.setCurrentIndex(
            window.mode_combo.findData("interior")
        )
        assert window.pages_spin.isEnabled() is False
        assert window.paper_combo.isEnabled() is False
        assert window.bleed_checkbox.isEnabled() is True

    def test_cover_mode_enables_cover_fields(self, qtbot) -> None:  # noqa: ANN001
        window = MainWindow()
        qtbot.addWidget(window)
        window.mode_combo.setCurrentIndex(window.mode_combo.findData("cover"))
        assert window.pages_spin.isEnabled() is True
        assert window.paper_combo.isEnabled() is True
        assert window.bleed_checkbox.isEnabled() is False


# ==============================================================================
# MainWindow - sélection de fichier
# ==============================================================================

class TestFileSelection:
    def test_selecting_file_enables_convert_button(
        self, qtbot, sample_png: Path  # noqa: ANN001
    ) -> None:
        window = MainWindow()
        qtbot.addWidget(window)
        window._on_file_selected(sample_png)
        assert window.convert_button.isEnabled() is True

    def test_selecting_file_updates_selected_file(
        self, qtbot, sample_png: Path  # noqa: ANN001
    ) -> None:
        window = MainWindow()
        qtbot.addWidget(window)
        window._on_file_selected(sample_png)
        assert window.selected_file == sample_png

    def test_selecting_file_updates_info_label(
        self, qtbot, sample_png: Path  # noqa: ANN001
    ) -> None:
        window = MainWindow()
        qtbot.addWidget(window)
        window._on_file_selected(sample_png)
        assert sample_png.name in window.file_info_label.text()

    def test_selecting_pdf_shows_no_preview_message(
        self, qtbot, tmp_path: Path  # noqa: ANN001
    ) -> None:
        pdf_path = tmp_path / "book.pdf"
        pdf_path.write_bytes(b"%PDF-1.4 fake content")
        window = MainWindow()
        qtbot.addWidget(window)
        window._on_file_selected(pdf_path)
        assert "PDF" in window.preview_label.text()


# ==============================================================================
# DropZone
# ==============================================================================

class TestDropZone:
    def test_drop_zone_accepts_drops(self, qtbot) -> None:  # noqa: ANN001
        drop_zone = DropZone()
        qtbot.addWidget(drop_zone)
        assert drop_zone.acceptDrops() is True

    def test_valid_file_drop_emits_signal(
        self, qtbot, sample_png: Path  # noqa: ANN001
    ) -> None:
        drop_zone = DropZone()
        qtbot.addWidget(drop_zone)

        with qtbot.waitSignal(drop_zone.file_dropped, timeout=1000) as blocker:
            drop_zone.file_dropped.emit(sample_png)

        assert blocker.args == [sample_png]


# ==============================================================================
# ConversionWorker
# ==============================================================================

class TestConversionWorker:
    def test_worker_emits_success_signal(
        self, qtbot, sample_png: Path, tmp_path: Path  # noqa: ANN001
    ) -> None:
        output_path = tmp_path / "output.png"
        worker = ConversionWorker(
            input_path=sample_png,
            output_path=output_path,
            trim_size_key="6x9",
            mode="interior",
            page_count=24,
            paper_type="white",
            apply_bleed=False,
        )

        with qtbot.waitSignal(worker.finished_successfully, timeout=5000):
            worker.start()
        worker.wait()

        assert output_path.exists()

    def test_worker_emits_failure_signal_on_missing_input(
        self, qtbot, tmp_path: Path  # noqa: ANN001
    ) -> None:
        worker = ConversionWorker(
            input_path=tmp_path / "missing.png",
            output_path=tmp_path / "output.png",
            trim_size_key="6x9",
            mode="interior",
            page_count=24,
            paper_type="white",
            apply_bleed=False,
        )

        with qtbot.waitSignal(worker.failed, timeout=5000):
            worker.start()
        worker.wait()


# ==============================================================================
# MainWindow - callbacks de fin de conversion
# ==============================================================================

class TestConversionCallbacks:
    def test_on_conversion_success_updates_status(self, qtbot) -> None:  # noqa: ANN001
        window = MainWindow()
        qtbot.addWidget(window)
        window.convert_button.setEnabled(False)

        window._on_conversion_success("output.png (100x200px @ 300 DPI)")

        assert "output.png" in window.status_label.text()
        assert window.convert_button.isEnabled() is True

    def test_on_conversion_failed_updates_status(
        self, qtbot, monkeypatch: pytest.MonkeyPatch  # noqa: ANN001
    ) -> None:
        window = MainWindow()
        qtbot.addWidget(window)
        window.convert_button.setEnabled(False)

        # Empêche l'ouverture réelle d'une boîte de dialogue modale QMessageBox
        monkeypatch.setattr(
            "src.gui.QMessageBox.critical", lambda *args, **kwargs: None
        )

        window._on_conversion_failed("Erreur simulée")

        assert "Erreur simulée" in window.status_label.text()
        assert window.convert_button.isEnabled() is True


# ==============================================================================
# Tests supplémentaires : conversion en mode cover
# ==============================================================================

class TestConversionWorkerCoverMode:
    def test_worker_cover_emits_success_signal(
        self, qtbot, sample_png: Path, tmp_path: Path  # noqa: ANN001
    ) -> None:
        output_path = tmp_path / "cover_output.png"
        worker = ConversionWorker(
            input_path=sample_png,
            output_path=output_path,
            trim_size_key="6x9",
            mode="cover",
            page_count=100,
            paper_type="white",
            apply_bleed=False,
        )

        with qtbot.waitSignal(worker.finished_successfully, timeout=5000):
            worker.start()
        worker.wait()

        assert output_path.exists()

    def test_worker_cover_emits_failure_on_invalid_pages(
        self, qtbot, tmp_path: Path  # noqa: ANN001
    ) -> None:
        worker = ConversionWorker(
            input_path=tmp_path / "nonexistent.png",
            output_path=tmp_path / "cover_out.png",
            trim_size_key="6x9",
            mode="cover",
            page_count=5,  # Trop peu de pages (min = 24)
            paper_type="white",
            apply_bleed=False,
        )

        with qtbot.waitSignal(worker.failed, timeout=5000):
            worker.start()
        worker.wait()
