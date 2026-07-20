"""
gui.py — Interface graphique SkyResize-Windows (PySide6).

Fonctionnalités :
    - Mode sombre moderne (inspiré VS / Adobe / Figma)
    - Sidebar de navigation
    - Drag & Drop de fichiers
    - Aperçu de l'image sélectionnée
    - Informations détaillées (nom, largeur, hauteur, DPI, poids)
    - Saisie de résolution personnalisée
    - Conversion PNG / JPG / PDF
    - Barre de progression
    - Logs en temps réel
    - Détection ImageMagick avec fenêtre de téléchargement
    - Vérification des mises à jour au démarrage
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QThread, Signal, QTimer
from PySide6.QtGui import QAction, QDragEnterEvent, QDropEvent, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QLineEdit,
)

from src.config import (
    APP_NAME,
    APP_VERSION,
    build_stylesheet,
    DARK_THEME,
    DEFAULT_DPI,
    ICONS_DIR,
    INPUT_FILE_FILTER,
    LOGO_PATH,
    OUTPUT_FILE_FILTER,
    PREVIEW_MIN_HEIGHT,
    SIDEBAR_WIDTH,
    SUPPORTED_INPUT_EXTENSIONS,
    WINDOW_DEFAULT_HEIGHT,
    WINDOW_DEFAULT_WIDTH,
    WINDOW_MIN_HEIGHT,
    WINDOW_MIN_WIDTH,
)
from src.converter import ConversionError, ConversionResult, FileConverter
from src.detector import ImageMagickNotFoundError, get_detector, is_imagemagick_available
from src.imagemagick import ImageMagickWrapper
from src.logger import get_logger, get_log_handler, set_log_level
from src.settings import AppSettings
from src.updater import UpdateManager, get_update_manager
from src.utils import format_bytes, format_dimensions, safe_stem
from src.version import get_version_string

logger = get_logger(__name__)


# ==============================================================================
# Thread de conversion
# ==============================================================================

# ==============================================================================
# Zone de glisser-déposer (DropZone)
# ==============================================================================

class DropZone(QFrame):
    """
    Zone de glisser-déposer (drag & drop) pour sélectionner un fichier
    image ou PDF. Supporte le clic (ouvre une boîte de dialogue) et le
    dépôt de fichier depuis le système.
    """

    file_dropped = Signal(Path)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(140)

        # Layout interne
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Icône / label central
        self.label = QLabel(
            "📁  Glissez-déposez une image ou un PDF ici\n"
            "          ou cliquez pour parcourir"
        )
        self.label.setObjectName("dropLabel")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setWordWrap(True)
        layout.addWidget(self.label)

    # ------------------------------------------------------------------
    # Drag & Drop events
    # ------------------------------------------------------------------

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        """Accepte l'événement si des fichiers sont glissés au-dessus."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setProperty("dragOver", True)
            self.style().unpolish(self)
            self.style().polish(self)

    def dragLeaveEvent(self, event) -> None:  # noqa: ANN001
        """Réinitialise le style lorsque le fichier quitte la zone."""
        self.setProperty("dragOver", False)
        self.style().unpolish(self)
        self.style().polish(self)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        """
        Traite le fichier déposé : vérifie l'extension et émet le signal
        `file_dropped` si le format est supporté.
        """
        self.setProperty("dragOver", False)
        self.style().unpolish(self)
        self.style().polish(self)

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
        """Ouvre une boîte de dialogue de sélection au clic."""
        file_path_str, _ = QFileDialog.getOpenFileName(
            self, "Sélectionner un fichier",
            filter=INPUT_FILE_FILTER,
        )
        if file_path_str:
            self.file_dropped.emit(Path(file_path_str))


# ==============================================================================
# Thread de conversion
# ==============================================================================

class ConversionWorker(QThread):
    """Exécute la conversion dans un thread séparé."""

    progress_changed = Signal(int)
    status_message = Signal(str)
    finished_successfully = Signal(str)
    failed = Signal(str)

    def __init__(
        self,
        converter: FileConverter,
        input_path: Path,
        output_path: Path,
        width_px: int,
        height_px: int,
        dpi: int,
        keep_ratio: bool = False,
    ) -> None:
        super().__init__()
        self.converter = converter
        self.input_path = input_path
        self.output_path = output_path
        self.width_px = width_px
        self.height_px = height_px
        self.dpi = dpi
        self.keep_ratio = keep_ratio

    def run(self) -> None:
        """Exécute la conversion."""
        try:
            self.progress_changed.emit(10)
            self.status_message.emit("🔍 Analyse du fichier source...")

            self.progress_changed.emit(30)
            self.status_message.emit("⚙️ Redimensionnement en cours...")

            result = self.converter.resize(
                self.input_path, self.output_path,
                self.width_px, self.height_px, self.dpi,
                maintain_aspect_ratio=self.keep_ratio,
            )

            self.progress_changed.emit(100)
            self.status_message.emit("✅ Conversion terminée !")
            self.finished_successfully.emit(
                f"{result.output_path.name}\n"
                f"📐 {result.width_px} x {result.height_px} px @ {result.dpi} DPI\n"
                f"📦 Taille : {format_bytes(result.output_size_bytes)}"
            )

        except ConversionError as exc:
            logger.error(f"Erreur de conversion : {exc}")
            self.failed.emit(f"❌ Erreur : {exc}")


# ==============================================================================
# Fenêtre principale
# ==============================================================================

class MainWindow(QMainWindow):
    """
    Fenêtre principale de l'application SkyResize v2.

    Orchestre l'ensemble de l'interface graphique :
        - Sidebar de navigation (Accueil, Convertisseur, Historique, etc.)
        - Panneau d'aperçu avec zone de glisser-déposer
        - Panneau de paramètres (largeur, hauteur, DPI, conversion)
        - Zone de logs en temps réel
        - Détection ImageMagick et vérification des mises à jour
    """

    def __init__(self) -> None:
        """Initialise la fenêtre principale et tous ses composants."""
        super().__init__()

        # ------------------------------------------------------------------
        # Apparence de la fenêtre
        # ------------------------------------------------------------------

        # 1. Charger le thème sombre (feuille de style QSS complète)
        self.setStyleSheet(build_stylesheet(DARK_THEME))

        # 2. Titre de la fenêtre
        self.setWindowTitle("SkyResize v2")

        # 3. Icône de la fenêtre
        icon_path = LOGO_PATH if LOGO_PATH.exists() else ICONS_DIR / "icon.png"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        # 4. Taille minimum (empêche un redimensionnement trop agressif)
        self.setMinimumSize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)

        # 5. Taille par défaut au lancement
        self.resize(WINDOW_DEFAULT_WIDTH, WINDOW_DEFAULT_HEIGHT)

        # ------------------------------------------------------------------
        # Services métier (couche basse)
        # ------------------------------------------------------------------

        # 6. Préférences utilisateur (QSettings)
        self.settings: AppSettings = AppSettings()

        # 7. Gestionnaire de mises à jour
        self.update_manager: UpdateManager = get_update_manager()

        # 8. Wrapper ImageMagick (accès bas niveau au binaire)
        self.imagemagick: ImageMagickWrapper = ImageMagickWrapper()

        # 9. Service de conversion de fichiers
        self.converter: FileConverter = FileConverter()

        # ------------------------------------------------------------------
        # État interne
        # ------------------------------------------------------------------

        # Fichier actuellement sélectionné (None si aucun)
        self.selected_file: Optional[Path] = None

        # Worker de conversion en cours (None si inactif)
        self.worker: Optional[ConversionWorker] = None

        # Page active dans la sidebar (par défaut : "accueil")
        self._current_page: str = "accueil"

        # ------------------------------------------------------------------
        # Construction de l'interface
        # ------------------------------------------------------------------

        # 10. Créer tous les widgets
        # 11. Créer tous les layouts
        self._build_ui()

        # 12. Connecter les signaux internes
        self._connect_signals()

        # ------------------------------------------------------------------
        # Vérifications au démarrage
        # ------------------------------------------------------------------

        # 13. Vérifier automatiquement la présence d'ImageMagick
        QTimer.singleShot(500, self._check_imagemagick)

        # 14. Vérifier les mises à jour (asynchrone, après le lancement)
        QTimer.singleShot(1000, self._check_updates)

        # 15. Initialiser le Drag & Drop (accepter les fichiers glissés)
        self.setAcceptDrops(True)

    # ------------------------------------------------------------------
    # Construction de l'interface utilisateur
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        """
        Construit l'architecture complète de l'interface :
        sidebar + panneau central (prévisualisation, paramètres, logs).
        """
        # Widget central
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Layout principal : sidebar | contenu (splitter horizontal)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Splitter pour redimensionnement flexible sidebar / contenu
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setHandleWidth(1)

        # --- Sidebar (navigation) ---
        self.sidebar = QWidget()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(SIDEBAR_WIDTH)
        self.sidebar_layout = QVBoxLayout(self.sidebar)
        self.sidebar_layout.setContentsMargins(8, 12, 8, 12)
        self.sidebar_layout.setSpacing(4)
        self._create_sidebar()
        self.splitter.addWidget(self.sidebar)

        # --- Panneau de contenu (droite) ---
        self.content_panel = QWidget()
        self.content_panel.setObjectName("content")
        self.content_layout = QVBoxLayout(self.content_panel)
        self.content_layout.setContentsMargins(20, 16, 20, 16)
        self.content_layout.setSpacing(12)

        # Sous-layout horizontal : aperçu (gauche) | paramètres (droite)
        self.content_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.content_splitter.setHandleWidth(1)

        # Panneau de prévisualisation (gauche)
        self.preview_container = QWidget()
        self.preview_container_layout = QVBoxLayout(self.preview_container)
        self.preview_container_layout.setContentsMargins(0, 0, 0, 0)
        self.preview_container_layout.setSpacing(8)
        self._create_preview_panel()
        self.content_splitter.addWidget(self.preview_container)

        # Panneau des paramètres (droite)
        self.right_panel = QWidget()
        self.right_panel_layout = QVBoxLayout(self.right_panel)
        self.right_panel_layout.setContentsMargins(0, 0, 0, 0)
        self.right_panel_layout.setSpacing(8)
        self._create_right_panel()
        self.content_splitter.addWidget(self.right_panel)

        # Proportions : 60% aperçu / 40% paramètres
        self.content_splitter.setSizes([600, 400])

        self.content_layout.addWidget(self.content_splitter, stretch=1)

        # Panneau de logs (en bas)
        self._create_log_panel()

        self.splitter.addWidget(self.content_panel)

        # Ajuster les proportions sidebar / contenu
        self.splitter.setStretchFactor(0, 0)  # Sidebar fixe
        self.splitter.setStretchFactor(1, 1)  # Contenu extensible
        self.splitter.setSizes([SIDEBAR_WIDTH, WINDOW_DEFAULT_WIDTH - SIDEBAR_WIDTH])

        main_layout.addWidget(self.splitter)

    # ------------------------------------------------------------------
    # Sidebar (navigation)
    # ------------------------------------------------------------------

    def _create_sidebar(self) -> None:
        """
        Crée les boutons de navigation dans la sidebar.

        Boutons :
            - Accueil      (page d'accueil / tableau de bord)
            - Convertisseur (conversion d'images/PDF)
            - Historique   (historique des conversions)
            - Paramètres   (préférences utilisateur)
            - À propos     (informations sur l'application)
        """
        # --- En-tête de la sidebar (logo / titre) ---
        header_label = QLabel("SkyResize")
        header_label.setObjectName("sectionTitle")
        header_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_label.setStyleSheet("font-size: 18px; padding: 12px 0 8px 0;")
        self.sidebar_layout.addWidget(header_label)

        # Séparateur visuel
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet("color: #3a3d5c;")
        self.sidebar_layout.addWidget(separator)

        # Espacement
        self.sidebar_layout.addSpacing(8)

        # --- Définition des pages de la sidebar ---
        sidebar_pages = [
            ("accueil",     "🏠   Accueil"),
            ("convertisseur", "🔄   Convertisseur"),
            ("historique",  "📋   Historique"),
            ("parametres",  "⚙️   Paramètres"),
            ("apropos",     "ℹ️   À propos"),
        ]

        # Dictionnaire pour stocker les boutons (accès rapide)
        self._sidebar_buttons: dict[str, QPushButton] = {}

        for page_id, label in sidebar_pages:
            button = QPushButton(label)
            button.setObjectName("sidebarButton")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setProperty("page_id", page_id)

            # Cliquer sur un bouton change de page
            button.clicked.connect(lambda checked=False, pid=page_id: self._switch_page(pid))

            self._sidebar_buttons[page_id] = button
            self.sidebar_layout.addWidget(button)

        # Espace extensible en bas pour pousser les boutons vers le haut
        self.sidebar_layout.addStretch(1)

        # --- Version en bas de la sidebar ---
        version_label = QLabel(f"v{get_version_string()}")
        version_label.setObjectName("versionLabel")
        version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        version_label.setStyleSheet("padding: 8px 0;")
        self.sidebar_layout.addWidget(version_label)

        # Activer la page "accueil" par défaut
        self._activate_sidebar_page("accueil")

    # ------------------------------------------------------------------
    # Panneau de prévisualisation
    # ------------------------------------------------------------------

    def _create_preview_panel(self) -> None:
        """
        Crée le panneau de prévisualisation contenant :
            - Zone de glisser-déposer (DropZone)
            - Aperçu de l'image sélectionnée
            - Informations sur le fichier (nom, dimensions, DPI, taille)
        """
        # -- Titre de section --
        preview_title = QLabel("Aperçu")
        preview_title.setObjectName("sectionTitle")
        self.preview_container_layout.addWidget(preview_title)

        # -- Zone de glisser-déposer --
        self.drop_zone = DropZone()
        self.preview_container_layout.addWidget(self.drop_zone)

        # -- Label d'aperçu de l'image --
        self.preview_label = QLabel("Aucun fichier sélectionné")
        self.preview_label.setObjectName("previewLabel")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setMinimumHeight(PREVIEW_MIN_HEIGHT)
        self.preview_label.setScaledContents(False)
        self.preview_label.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self.preview_container_layout.addWidget(self.preview_label, stretch=1)

        # -- Informations détaillées du fichier (nom, dimensions, DPI, poids) --
        self.file_info_label = QLabel("")
        self.file_info_label.setObjectName("fileInfoLabel")
        self.file_info_label.setWordWrap(True)
        self.preview_container_layout.addWidget(self.file_info_label)

    # ------------------------------------------------------------------
    # Panneau droit (paramètres de conversion)
    # ------------------------------------------------------------------

    def _create_right_panel(self) -> None:
        """
        Crée le panneau des paramètres de conversion contenant :
            - Largeur (en pixels)
            - Hauteur (en pixels)
            - DPI
            - Checkbox "Maintenir les proportions"
            - Bouton "Convertir"
            - Barre de progression
        """
        # -- Titre de section --
        params_title = QLabel("Paramètres de conversion")
        params_title.setObjectName("sectionTitle")
        self.right_panel_layout.addWidget(params_title)

        # -- Grille de paramètres --
        grid_layout = QVBoxLayout()
        grid_layout.setSpacing(10)

        # Largeur
        width_layout = QHBoxLayout()
        width_layout.addWidget(QLabel("Largeur (px) :"))
        self.width_spin = QSpinBox()
        self.width_spin.setRange(1, 10000)
        self.width_spin.setValue(1200)
        self.width_spin.setSuffix(" px")
        width_layout.addWidget(self.width_spin)
        grid_layout.addLayout(width_layout)

        # Hauteur
        height_layout = QHBoxLayout()
        height_layout.addWidget(QLabel("Hauteur (px) :"))
        self.height_spin = QSpinBox()
        self.height_spin.setRange(1, 10000)
        self.height_spin.setValue(1800)
        self.height_spin.setSuffix(" px")
        height_layout.addWidget(self.height_spin)
        grid_layout.addLayout(height_layout)

        # DPI
        dpi_layout = QHBoxLayout()
        dpi_layout.addWidget(QLabel("DPI :"))
        self.dpi_spin = QSpinBox()
        self.dpi_spin.setRange(72, 1200)
        self.dpi_spin.setValue(DEFAULT_DPI)
        self.dpi_spin.setSuffix(" DPI")
        dpi_layout.addWidget(self.dpi_spin)
        grid_layout.addLayout(dpi_layout)

        # Checkbox : Maintenir les proportions
        self.keep_aspect_checkbox = QCheckBox("Maintenir les proportions")
        self.keep_aspect_checkbox.setChecked(True)
        grid_layout.addWidget(self.keep_aspect_checkbox)

        self.right_panel_layout.addLayout(grid_layout)

        # Espace extensible
        self.right_panel_layout.addStretch(1)

        # -- Bouton Convertir --
        self.convert_button = QPushButton("🔄  Convertir")
        self.convert_button.setObjectName("convertButton")
        self.convert_button.setEnabled(False)  # Désactivé tant qu'aucun fichier
        self.convert_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.right_panel_layout.addWidget(self.convert_button)

        # -- Barre de progression --
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.right_panel_layout.addWidget(self.progress_bar)

        # -- Status / message --
        self.status_label = QLabel("")
        self.status_label.setObjectName("fileInfoLabel")
        self.status_label.setWordWrap(True)
        self.right_panel_layout.addWidget(self.status_label)

    # ------------------------------------------------------------------
    # Panneau de logs
    # ------------------------------------------------------------------

    def _create_log_panel(self) -> None:
        """
        Crée le panneau de logs en bas de l'interface, basé sur un
        QTextEdit non éditable, qui affiche les messages d'information,
        d'erreur et de statut en temps réel.
        """
        # -- Titre de section --
        log_title = QLabel("Journal")
        log_title.setObjectName("sectionTitle")
        self.content_layout.addWidget(log_title)

        # -- Zone de texte des logs --
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMinimumHeight(100)
        self.log_output.setMaximumHeight(160)
        self.log_output.setPlaceholderText("Les messages de statut apparaîtront ici...")
        self.content_layout.addWidget(self.log_output)

    # ------------------------------------------------------------------
    # Slots (gestion des événements)
    # ------------------------------------------------------------------

    def open_file(self, file_path: Optional[Path] = None) -> None:
        """
        Ouvre un fichier via la boîte de dialogue ou utilise le chemin
        fourni (depuis le drag & drop). Met à jour l'aperçu et active
        le bouton de conversion.

        Args:
            file_path: Chemin du fichier à ouvrir (None = boîte de dialogue).
        """
        if file_path is None:
            # Boîte de dialogue — pas de drag & drop
            file_path_str, _ = QFileDialog.getOpenFileName(
                self, "Sélectionner un fichier",
                filter=INPUT_FILE_FILTER,
            )
            if not file_path_str:
                return
            file_path = Path(file_path_str)

        # Valider l'extension
        if file_path.suffix.lower() not in SUPPORTED_INPUT_EXTENSIONS:
            QMessageBox.warning(
                self, "Format non supporté",
                f"Le format '{file_path.suffix}' n'est pas supporté.\n"
                f"Formats acceptés : {', '.join(SUPPORTED_INPUT_EXTENSIONS)}",
            )
            return

        # Mettre à jour l'état
        self.selected_file = file_path
        self.convert_button.setEnabled(True)
        self.status_label.setText("")
        self.append_log(f"📂 Fichier sélectionné : {file_path.name}")

        # Mettre à jour l'aperçu
        self.update_preview(file_path)

    def update_preview(self, file_path: Path) -> None:
        """
        Met à jour l'affichage de l'aperçu et les informations
        du fichier sélectionné.

        Args:
            file_path: Chemin du fichier à prévisualiser.
        """
        # --- Taille du fichier ---
        size_bytes = file_path.stat().st_size
        size_str = format_bytes(size_bytes)

        # --- Dimensions (via ImageMagick si possible) ---
        dimensions_str = ""
        dpi_str = ""

        try:
            info = self.imagemagick.get_image_info(file_path)
            dimensions_str = format_dimensions(info.width_px, info.height_px)
            dpi_str = f"{info.dpi_x:.0f} DPI"
        except Exception:
            # ImageMagick peut échouer (fichier non image, etc.)
            dimensions_str = "—"
            dpi_str = "—"

        # --- Aperçu visuel (image uniquement, pas PDF) ---
        if file_path.suffix.lower() in (".png", ".jpg", ".jpeg"):
            pixmap = QPixmap(str(file_path))
            if not pixmap.isNull():
                scaled = pixmap.scaled(
                    self.preview_label.width(),
                    self.preview_label.height(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self.preview_label.setPixmap(scaled)
            else:
                self.preview_label.setText("⚠️ Impossible de charger l'aperçu")
        else:
            # PDF : pas d'aperçu direct
            self.preview_label.setText("📄  Fichier PDF sélectionné\n(aperçu non disponible)")

        # --- Informations détaillées ---
        self.file_info_label.setText(
            f"📄  {file_path.name}\n"
            f"📐  {dimensions_str}\n"
            f"🔍  {dpi_str}\n"
            f"📦  {size_str}"
        )

        # --- Pré-remplir les champs de dimension ---
        if dimensions_str != "—":
            try:
                parts = dimensions_str.replace(" px", "").split(" x ")
                if len(parts) == 2:
                    self.width_spin.setValue(int(parts[0]))
                    self.height_spin.setValue(int(parts[1]))
            except (ValueError, IndexError):
                pass  # Conserver les valeurs par défaut

    def convert_file(self) -> None:
        """
        Lance la conversion dans un thread séparé (ConversionWorker).
        Désactive le bouton Convertir pendant l'exécution.
        """
        # Vérifications préalables
        if not self.selected_file:
            QMessageBox.warning(self, "Aucun fichier", "Veuillez sélectionner un fichier.")
            return

        if not is_imagemagick_available():
            QMessageBox.critical(
                self, "ImageMagick requis",
                "ImageMagick est nécessaire pour effectuer la conversion.\n"
                "Veuillez l'installer puis redémarrer l'application.",
            )
            return

        # Boîte de dialogue pour choisir l'emplacement de sortie
        suggested_name = f"{safe_stem(self.selected_file)}_resized"
        output_path_str, selected_filter = QFileDialog.getSaveFileName(
            self, "Enregistrer sous",
            str(self.selected_file.with_stem(suggested_name).with_suffix(".png")),
            filter=OUTPUT_FILE_FILTER,
        )
        if not output_path_str:
            return

        output_path = Path(output_path_str)

        # Valeurs des paramètres
        width = self.width_spin.value()
        height = self.height_spin.value()
        dpi = self.dpi_spin.value()
        keep_ratio = self.keep_aspect_checkbox.isChecked()

        # Désactiver l'interface pendant la conversion
        self.convert_button.setEnabled(False)
        self.progress_bar.setValue(0)
        self.status_label.setText("⏳ Conversion en cours...")
        self.append_log(f"⚙️  Début de la conversion vers {output_path.name}")

        # Créer et lancer le worker
        self.worker = ConversionWorker(
            converter=self.converter,
            input_path=self.selected_file,
            output_path=output_path,
            width_px=width,
            height_px=height,
            dpi=dpi,
            keep_ratio=keep_ratio,
        )

        self.worker.progress_changed.connect(self.progress_bar.setValue)
        self.worker.status_message.connect(self.status_label.setText)
        self.worker.finished_successfully.connect(self.show_success)
        self.worker.failed.connect(self.show_error)
        self.worker.start()

    def append_log(self, message: str) -> None:
        """
        Ajoute un message horodaté au panneau de logs.

        Args:
            message: Message texte à afficher (peut contenir des emojis).
        """
        from datetime import datetime

        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted = f"[{timestamp}] {message}"
        self.log_output.append(formatted)

        # Défiler automatiquement vers le bas pour voir les nouveaux messages
        scrollbar = self.log_output.verticalScrollBar()
        if scrollbar:
            scrollbar.setValue(scrollbar.maximum())

    def show_error(self, error_message: str) -> None:
        """
        Affiche un message d'erreur dans le panneau de logs, la barre
        de statut et une boîte de dialogue.

        Args:
            error_message: Description de l'erreur.
        """
        logger.error(error_message)
        self.append_log(f"❌ {error_message}")
        self.status_label.setText(f"❌ {error_message}")
        self.progress_bar.setValue(0)
        self.convert_button.setEnabled(self.selected_file is not None)

        QMessageBox.critical(self, "Erreur", error_message)

    def show_success(self, success_message: str) -> None:
        """
        Affiche un message de succès dans le panneau de logs et la
        barre de statut.

        Args:
            success_message: Description du résultat réussi.
        """
        logger.info(success_message)
        self.append_log(f"✅ {success_message}")
        self.status_label.setText(f"✅ {success_message}")
        self.progress_bar.setValue(100)
        self.convert_button.setEnabled(True)

    # ------------------------------------------------------------------
    # Navigation dans la sidebar
    # ------------------------------------------------------------------

    def _switch_page(self, page_id: str) -> None:
        """
        Bascule vers la page demandée dans la sidebar.

        Args:
            page_id: Identifiant de la page cible
                     ("accueil", "convertisseur", "historique",
                      "parametres", "apropos").
        """
        if page_id == self._current_page:
            return  # Déjà sur cette page

        logger.debug(f"Navigation : {self._current_page} -> {page_id}")
        self._current_page = page_id
        self._activate_sidebar_page(page_id)

        # Afficher/masquer les sections selon la page
        is_converter = page_id == "convertisseur"
        self.preview_container.setVisible(is_converter)
        self.right_panel.setVisible(is_converter)
        self.drop_zone.setVisible(is_converter)
        self.log_output.setVisible(True)

        # Pages spéciales
        if page_id == "accueil":
            self.preview_label.setText("🏠  Bienvenue sur SkyResize v2\nSélectionnez « Convertisseur » dans la sidebar pour commencer.")
            self.file_info_label.setText("Outil de redimensionnement d'images et PDF pour Windows.")
        elif page_id == "apropos":
            self.preview_label.setText(
                f"ℹ️  À propos de {APP_NAME} v{get_version_string()}\n\n"
                f"Application de redimensionnement d'images et PDF.\n"
                f"Optimisée pour Windows.\n\n"
                f"Technologies : PySide6, ImageMagick, Python"
            )
            self.file_info_label.setText("© 2026 SkyResize Project — Licence MIT")
        elif page_id == "historique":
            self.preview_label.setText("📋  Historique des conversions\n(Fonctionnalité à venir)")
            self.file_info_label.setText("")
        elif page_id == "parametres":
            self.preview_label.setText("⚙️  Paramètres\n(Fonctionnalité à venir)")
            self.file_info_label.setText("")

    def _activate_sidebar_page(self, page_id: str) -> None:
        """
        Met à jour l'état visuel des boutons de la sidebar :
        seul le bouton de la page active est coché.

        Args:
            page_id: Identifiant de la page à activer.
        """
        for pid, button in self._sidebar_buttons.items():
            button.setChecked(pid == page_id)

    # ------------------------------------------------------------------
    # Connexion des signaux
    # ------------------------------------------------------------------

    def _connect_signals(self) -> None:
        """Connecte tous les signaux internes de la fenêtre principale."""
        # DropZone -> ouverture de fichier
        self.drop_zone.file_dropped.connect(self.open_file)

        # Bouton Convertir
        self.convert_button.clicked.connect(self.convert_file)

    # ------------------------------------------------------------------
    # Vérifications au démarrage
    # ------------------------------------------------------------------

    def _check_imagemagick(self) -> None:
        """
        Vérifie la présence d'ImageMagick sur le système au démarrage.
        Affiche une boîte de dialogue de téléchargement si absent.
        """
        if is_imagemagick_available():
            logger.info("✅ ImageMagick détecté sur le système")
            self.append_log("✅ ImageMagick détecté sur le système")
        else:
            logger.warning("⚠️ ImageMagick introuvable sur le système")
            self.append_log("⚠️ ImageMagick introuvable — certaines fonctionnalités seront limitées")
            self._show_imagemagick_download_dialog()

    def _check_updates(self) -> None:
        """
        Vérifie asynchronement si une nouvelle version de SkyResize
        est disponible via le UpdateManager.
        """
        try:
            if self.settings.get_update_check_enabled():
                logger.debug("Vérification des mises à jour...")
                self.append_log("🔍 Vérification des mises à jour...")

                result = self.update_manager.check_for_updates(force=False)

                if result.error:
                    logger.debug(f"Vérification des mises à jour : {result.error}")
                elif result.update_available and result.update_info:
                    skipped = self.update_manager.get_skipped_version()
                    if result.update_info.version_str != skipped:
                        logger.info(f"Mise à jour disponible : {result.update_info.version_str}")
                        self.append_log(
                            f"⬆️  Mise à jour disponible : {result.update_info.version_str}"
                        )
                        self._show_update_dialog(result.update_info)
                    else:
                        logger.debug(f"Version {result.update_info.version_str} ignorée")
                else:
                    logger.debug("Version à jour.")
        except Exception as exc:
            logger.debug(f"Vérification des mises à jour ignorée : {exc}")

    def _show_update_dialog(self, update_info) -> None:
        """
        Affiche une boîte de dialogue de mise à jour disponible.

        Args:
            update_info: Informations sur la mise à jour.
        """
        changelog_text = ""
        if update_info.changelog:
            changelog_text = "\n\nNouveautés :\n" + "\n".join(
                f"• {item}" for item in update_info.changelog
            )

        dialog = QMessageBox(self)
        dialog.setWindowTitle("Mise à jour disponible")
        dialog.setText(
            f"Une nouvelle version de SkyResize est disponible !\n\n"
            f"Version actuelle : {get_version_string()}\n"
            f"Nouvelle version : {update_info.version_str}\n"
            f"Date de sortie : {update_info.release_date}"
            f"{changelog_text}\n\n"
            f"Souhaitez-vous la télécharger ?"
        )
        download_button = dialog.addButton(
            "Télécharger", QMessageBox.ButtonRole.AcceptRole
        )
        skip_button = dialog.addButton(
            "Ignorer cette version", QMessageBox.ButtonRole.RejectRole
        )
        later_button = dialog.addButton(
            "Plus tard", QMessageBox.ButtonRole.DestructiveRole
        )
        dialog.setDefaultButton(download_button)

        dialog.exec()

        if dialog.clickedButton() == download_button:
            import webbrowser
            webbrowser.open(update_info.download_url)
            self.append_log(
                f"⬆️  Redirection vers le téléchargement de la version {update_info.version_str}"
            )
        elif dialog.clickedButton() == skip_button:
            self.update_manager.skip_version(update_info.version_str)
            self.append_log(f"⏭️  Version {update_info.version_str} ignorée")

    def _show_imagemagick_download_dialog(self) -> None:
        """
        Affiche une boîte de dialogue invitant l'utilisateur à télécharger
        ImageMagick si le binaire n'est pas détecté.
        """
        dialog = QMessageBox(self)
        dialog.setWindowTitle("ImageMagick requis")
        dialog.setText(
            "ImageMagick est introuvable sur ce système.\n\n"
            "SkyResize a besoin d'ImageMagick pour effectuer les "
            "conversions d'images et de PDF.\n\n"
            "Souhaitez-vous télécharger ImageMagick maintenant ?"
        )
        dialog.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        dialog.setDefaultButton(QMessageBox.StandardButton.Yes)

        if dialog.exec() == QMessageBox.StandardButton.Yes:
            import webbrowser
            webbrowser.open(get_detector().download_url)
            self.append_log("🌐 Redirection vers la page de téléchargement ImageMagick...")
            
