"""
gui.py
======

Interface graphique de SkyResize, construite avec PySide6.

Fonctionnalités :
    - Glisser-déposer (drag & drop) de fichiers image/PDF
    - Sélection de fichier via boîte de dialogue
    - Aperçu de l'image sélectionnée
    - Choix du format KDP (trim size), du type de papier, du nombre de
      pages et du fond perdu
    - Bouton "Convertir" avec barre de progression
    - Thème sombre moderne, basé sur la palette `constants.DARK_THEME`
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from src.constants import (
    APP_NAME,
    DARK_THEME,
    DEFAULT_DPI,
    DEFAULT_TRIM_SIZE_KEY,
    DEFAULT_WINDOW_HEIGHT,
    DEFAULT_WINDOW_WIDTH,
    ICONS_DIR,
    KDP_TRIM_SIZES,
    PaperType,
    SUPPORTED_INPUT_EXTENSIONS,
)
from src.converter import ConversionError, FileConverter
from src.logger import get_logger

logger = get_logger(__name__)


# ==============================================================================
# Feuille de style (thème sombre)
# ==============================================================================

def _build_stylesheet() -> str:
    """
    Construit la feuille de style Qt (QSS) du thème sombre à partir de la
    palette centralisée dans `constants.DARK_THEME`.

    Returns:
        str: feuille de style QSS complète.
    """
    theme = DARK_THEME
    return f"""
        QMainWindow, QWidget {{
            background-color: {theme.background};
            color: {theme.text_primary};
            font-family: 'Segoe UI', 'Ubuntu', sans-serif;
            font-size: 13px;
        }}
        QFrame#dropZone {{
            background-color: {theme.surface};
            border: 2px dashed {theme.border};
            border-radius: 10px;
        }}
        QFrame#dropZone:hover {{
            border-color: {theme.primary};
        }}
        QLabel#dropLabel {{
            color: {theme.text_secondary};
            font-size: 14px;
        }}
        QLabel#previewLabel {{
            background-color: {theme.surface};
            border: 1px solid {theme.border};
            border-radius: 8px;
        }}
        QLabel#sectionTitle {{
            color: {theme.text_secondary};
            font-weight: bold;
            font-size: 12px;
            text-transform: uppercase;
            padding-top: 6px;
        }}
        QPushButton {{
            background-color: {theme.surface_alt};
            color: {theme.text_primary};
            border: 1px solid {theme.border};
            border-radius: 6px;
            padding: 8px 16px;
        }}
        QPushButton:hover {{
            background-color: {theme.border};
        }}
        QPushButton#convertButton {{
            background-color: {theme.primary};
            color: {theme.background};
            font-weight: bold;
            padding: 10px 20px;
            border: none;
        }}
        QPushButton#convertButton:hover {{
            background-color: {theme.primary_hover};
        }}
        QPushButton#convertButton:disabled {{
            background-color: {theme.border};
            color: {theme.text_secondary};
        }}
        QComboBox, QSpinBox {{
            background-color: {theme.surface};
            border: 1px solid {theme.border};
            border-radius: 6px;
            padding: 6px;
            color: {theme.text_primary};
        }}
        QCheckBox {{
            spacing: 8px;
        }}
        QProgressBar {{
            background-color: {theme.surface};
            border: 1px solid {theme.border};
            border-radius: 6px;
            text-align: center;
            color: {theme.text_primary};
        }}
        QProgressBar::chunk {{
            background-color: {theme.accent};
            border-radius: 6px;
        }}
    """


# ==============================================================================
# Worker de conversion (thread séparé pour ne pas geler l'UI)
# ==============================================================================

class ConversionWorker(QThread):
    """
    Exécute la conversion/redimensionnement dans un thread séparé afin de
    ne pas bloquer l'interface graphique pendant le traitement.
    """

    progress_changed = Signal(int)
    finished_successfully = Signal(str)
    failed = Signal(str)

    def __init__(
        self,
        input_path: Path,
        output_path: Path,
        trim_size_key: str,
        mode: str,
        page_count: int,
        paper_type: str,
        apply_bleed: bool,
        dpi: int = DEFAULT_DPI,
    ) -> None:
        super().__init__()
        self.input_path = input_path
        self.output_path = output_path
        self.trim_size_key = trim_size_key
        self.mode = mode
        self.page_count = page_count
        self.paper_type = paper_type
        self.apply_bleed = apply_bleed
        self.dpi = dpi

    def run(self) -> None:
        """Exécute la conversion demandée (appelé automatiquement par Qt)."""
        try:
            self.progress_changed.emit(20)
            converter = FileConverter(dpi=self.dpi)

            self.progress_changed.emit(50)
            if self.mode == "cover":
                result = converter.resize_cover_to_kdp(
                    self.input_path, self.output_path, self.trim_size_key,
                    self.page_count, self.paper_type,
                )
            else:
                result = converter.resize_interior_to_kdp(
                    self.input_path, self.output_path, self.trim_size_key,
                    apply_bleed=self.apply_bleed,
                )

            self.progress_changed.emit(100)
            self.finished_successfully.emit(
                f"{result.output_path.name} ({result.width_px}x{result.height_px}px @ {result.dpi} DPI)"
            )

        except ConversionError as exc:
            self.failed.emit(str(exc))
        except Exception as exc:  # garde-fou pour toute erreur inattendue
            logger.exception("Erreur inattendue pendant la conversion")
            self.failed.emit(f"Erreur inattendue : {exc}")


# ==============================================================================
# Zone de glisser-déposer
# ==============================================================================

class DropZone(QFrame):
    """Zone de glisser-déposer (drag & drop) pour la sélection de fichiers."""

    file_dropped = Signal(Path)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(120)

        layout = QVBoxLayout(self)
        self.label = QLabel("📂 Glissez-déposez une image ou un PDF ici\nou cliquez pour parcourir")
        self.label.setObjectName("dropLabel")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.label)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        """Accepte l'événement si des fichiers sont glissés au-dessus de la zone."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        """Traite le fichier déposé et émet le signal `file_dropped`."""
        urls = event.mimeData().urls()
        if not urls:
            return

        file_path = Path(urls[0].toLocalFile())
        if file_path.suffix.lower() in SUPPORTED_INPUT_EXTENSIONS:
            self.file_dropped.emit(file_path)
        else:
            QMessageBox.warning(
                self, "Format non supporté",
                f"Le format '{file_path.suffix}' n'est pas supporté.\n"
                f"Formats acceptés : {', '.join(SUPPORTED_INPUT_EXTENSIONS)}",
            )

    def mousePressEvent(self, event) -> None:  # noqa: ANN001
        """Ouvre une boîte de dialogue de sélection de fichier au clic."""
        file_path_str, _ = QFileDialog.getOpenFileName(
            self, "Sélectionner un fichier",
            filter=f"Fichiers supportés (*{' *'.join(SUPPORTED_INPUT_EXTENSIONS)})",
        )
        if file_path_str:
            self.file_dropped.emit(Path(file_path_str))


# ==============================================================================
# Fenêtre principale
# ==============================================================================

class MainWindow(QMainWindow):
    """Fenêtre principale de l'application SkyResize."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} — Redimensionnement KDP")
        self.resize(DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT)
        self.setStyleSheet(_build_stylesheet())
        self._apply_window_icon()

        self.selected_file: Optional[Path] = None
        self.worker: Optional[ConversionWorker] = None

        self._build_ui()

    def _apply_window_icon(self) -> None:
        """
        Applique l'icône de l'application à la fenêtre, si le fichier
        d'icône est disponible dans assets/icons/.
        """
        icon_path = ICONS_DIR / "icon.png"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

    # -------------------------------------------------------------------
    # Construction de l'interface
    # -------------------------------------------------------------------

    def _build_ui(self) -> None:
        """Construit l'ensemble des widgets de la fenêtre principale."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        main_layout.addLayout(self._build_left_panel(), stretch=1)
        main_layout.addLayout(self._build_right_panel(), stretch=1)

    def _build_left_panel(self) -> QVBoxLayout:
        """Construit le panneau gauche : drop zone + aperçu."""
        layout = QVBoxLayout()

        self.drop_zone = DropZone()
        self.drop_zone.file_dropped.connect(self._on_file_selected)
        layout.addWidget(self.drop_zone)

        preview_title = QLabel("Aperçu")
        preview_title.setObjectName("sectionTitle")
        layout.addWidget(preview_title)

        self.preview_label = QLabel("Aucun fichier sélectionné")
        self.preview_label.setObjectName("previewLabel")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setMinimumHeight(300)
        self.preview_label.setScaledContents(False)
        layout.addWidget(self.preview_label, stretch=1)

        self.file_info_label = QLabel("")
        self.file_info_label.setWordWrap(True)
        layout.addWidget(self.file_info_label)

        return layout

    def _build_right_panel(self) -> QVBoxLayout:
        """Construit le panneau droit : paramètres KDP + bouton convertir."""
        layout = QVBoxLayout()

        options_title = QLabel("Paramètres KDP")
        options_title.setObjectName("sectionTitle")
        layout.addWidget(options_title)

        grid = QGridLayout()
        grid.setSpacing(10)
        row = 0

        grid.addWidget(QLabel("Mode :"), row, 0)
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("Page intérieure", "interior")
        self.mode_combo.addItem("Couverture complète", "cover")
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        grid.addWidget(self.mode_combo, row, 1)
        row += 1

        grid.addWidget(QLabel("Format KDP (trim) :"), row, 0)
        self.trim_combo = QComboBox()
        for key, trim_size in sorted(KDP_TRIM_SIZES.items()):
            self.trim_combo.addItem(trim_size.label, key)
        default_index = self.trim_combo.findData(DEFAULT_TRIM_SIZE_KEY)
        if default_index >= 0:
            self.trim_combo.setCurrentIndex(default_index)
        grid.addWidget(self.trim_combo, row, 1)
        row += 1

        grid.addWidget(QLabel("Type de papier :"), row, 0)
        self.paper_combo = QComboBox()
        self.paper_combo.addItem("Blanc", PaperType.WHITE)
        self.paper_combo.addItem("Crème", PaperType.CREAM)
        self.paper_combo.addItem("Couleur standard", PaperType.COLOR)
        self.paper_combo.addItem("Couleur premium", PaperType.COLOR_PREMIUM)
        grid.addWidget(self.paper_combo, row, 1)
        row += 1

        grid.addWidget(QLabel("Nombre de pages :"), row, 0)
        self.pages_spin = QSpinBox()
        self.pages_spin.setRange(24, 999)
        self.pages_spin.setValue(24)
        grid.addWidget(self.pages_spin, row, 1)
        row += 1

        self.bleed_checkbox = QCheckBox("Appliquer le fond perdu (bleed)")
        grid.addWidget(self.bleed_checkbox, row, 0, 1, 2)
        row += 1

        layout.addLayout(grid)
        layout.addStretch(1)

        self.convert_button = QPushButton("🚀 Convertir")
        self.convert_button.setObjectName("convertButton")
        self.convert_button.setEnabled(False)
        self.convert_button.clicked.connect(self._on_convert_clicked)
        layout.addWidget(self.convert_button)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self._on_mode_changed()  # Initialise la visibilité des champs cover

        return layout

    # -------------------------------------------------------------------
    # Gestion des événements
    # -------------------------------------------------------------------

    def _on_mode_changed(self) -> None:
        """Active/désactive les champs pertinents selon le mode choisi."""
        is_cover = self.mode_combo.currentData() == "cover"
        self.pages_spin.setEnabled(is_cover)
        self.paper_combo.setEnabled(is_cover)
        self.bleed_checkbox.setEnabled(not is_cover)

    def _on_file_selected(self, file_path: Path) -> None:
        """Met à jour l'aperçu et les infos lorsqu'un fichier est sélectionné."""
        self.selected_file = file_path
        self.convert_button.setEnabled(True)
        self.status_label.setText("")

        if file_path.suffix.lower() != ".pdf":
            pixmap = QPixmap(str(file_path))
            if not pixmap.isNull():
                scaled = pixmap.scaled(
                    self.preview_label.width(), self.preview_label.height(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self.preview_label.setPixmap(scaled)
        else:
            self.preview_label.setText("📄 Fichier PDF sélectionné\n(aperçu non disponible)")

        size_kb = file_path.stat().st_size / 1024
        self.file_info_label.setText(f"📄 {file_path.name} — {size_kb:.1f} Ko")

    def _on_convert_clicked(self) -> None:
        """Lance la conversion dans un thread séparé."""
        if not self.selected_file:
            return

        output_path_str, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer sous", str(self.selected_file.with_stem(
                f"{self.selected_file.stem}_kdp"
            )),
        )
        if not output_path_str:
            return

        self.convert_button.setEnabled(False)
        self.progress_bar.setValue(0)
        self.status_label.setText("⏳ Conversion en cours...")

        self.worker = ConversionWorker(
            input_path=self.selected_file,
            output_path=Path(output_path_str),
            trim_size_key=self.trim_combo.currentData(),
            mode=self.mode_combo.currentData(),
            page_count=self.pages_spin.value(),
            paper_type=self.paper_combo.currentData(),
            apply_bleed=self.bleed_checkbox.isChecked(),
        )
        self.worker.progress_changed.connect(self.progress_bar.setValue)
        self.worker.finished_successfully.connect(self._on_conversion_success)
        self.worker.failed.connect(self._on_conversion_failed)
        self.worker.start()

    def _on_conversion_success(self, message: str) -> None:
        """Callback appelé lorsque la conversion se termine avec succès."""
        self.status_label.setText(f"✅ {message}")
        self.convert_button.setEnabled(True)

    def _on_conversion_failed(self, message: str) -> None:
        """Callback appelé lorsque la conversion échoue."""
        self.status_label.setText(f"❌ {message}")
        self.convert_button.setEnabled(True)
        QMessageBox.critical(self, "Erreur de conversion", message)


# ==============================================================================
# Point d'entrée GUI
# ==============================================================================

def launch_gui() -> int:
    """
    Lance l'application graphique SkyResize.

    Returns:
        int: code de sortie de l'application Qt.
    """
    app = QApplication.instance() or QApplication([])

    icon_path = ICONS_DIR / "icon.png"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    launch_gui()
