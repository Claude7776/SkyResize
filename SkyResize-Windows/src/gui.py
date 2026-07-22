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

from PySide6.QtCore import Qt, QThread, Signal, QTimer, QEasingCurve, QPropertyAnimation
from PySide6.QtGui import QAction, QDragEnterEvent, QDropEvent, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGraphicsOpacityEffect,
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
    DEFAULT_DPI,
    DEFAULT_TRIM_SIZE_KEY,
    get_theme_by_name,
    ICONS_DIR,
    IMAGES_DIR,
    INPUT_FILE_FILTER,
    KDP_TRIM_SIZES,
    LIGHT_THEME,
    LOGO_PATH,
    MAX_PAGE_COUNT_BW,
    MIN_PAGE_COUNT,
    OUTPUT_FILE_FILTER,
    PaperType,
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
from src.i18n import AVAILABLE_LANGUAGES, get_language, set_language, tr
from src.icons import icon, icon_pixmap, icon_size
from src.imagemagick import ImageMagickWrapper
from src.kdp_calculator import CalculationError, KDPCalculator
from src.logger import get_logger, get_log_handler, set_log_level
from src.settings import AppSettings
from src.updater import UpdateManager, get_update_manager
from src.utils import format_bytes, format_dimensions, safe_stem
from src.version import get_version_string

logger = get_logger(__name__)

# Thème actif pour cette session : lu une fois au chargement du module,
# depuis les préférences sauvegardées (voir Paramètres). Un changement de
# thème est appliqué au redémarrage suivant de l'application.
ACTIVE_THEME = get_theme_by_name(AppSettings().get_theme())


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

        # Icône centrale
        self.icon_label = QLabel()
        self.icon_label.setPixmap(icon_pixmap("folder", ACTIVE_THEME.text_secondary, 36))
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.icon_label)

        # Texte d'instructions
        self.label = QLabel(tr("dropzone.instructions"))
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
                self, tr("dropzone.unsupported_format.title"),
                tr(
                    "dropzone.unsupported_format.text",
                    suffix=file_path.suffix,
                    formats=", ".join(SUPPORTED_INPUT_EXTENSIONS),
                ),
            )

    def mousePressEvent(self, event) -> None:  # noqa: ANN001
        """Ouvre une boîte de dialogue de sélection au clic."""
        file_path_str, _ = QFileDialog.getOpenFileName(
            self, tr("dialog.select_file.title"),
            filter=INPUT_FILE_FILTER,
        )
        if file_path_str:
            self.file_dropped.emit(Path(file_path_str))


# ==============================================================================
# Diaporama d'accueil (onboarding)
# ==============================================================================

class OnboardingCarousel(QWidget):
    """
    Diaporama immersif affiché sur la page Accueil : une diapositive
    (icône + titre + description) à la fois, défilement automatique et
    indicateurs cliquables — dans l'esprit d'un écran d'installation
    (ex: le diaporama d'installation d'Ubuntu).
    """

    # (icône, clé de traduction titre, clé de traduction description) de
    # chaque diapositive.
    _SLIDES: tuple[tuple[str, str, str], ...] = (
        ("home", "onboarding.slide1.title", "onboarding.slide1.desc"),
        ("folder", "onboarding.slide2.title", "onboarding.slide2.desc"),
        ("resize", "onboarding.slide3.title", "onboarding.slide3.desc"),
        ("convert", "onboarding.slide4.title", "onboarding.slide4.desc"),
        ("check", "onboarding.slide5.title", "onboarding.slide5.desc"),
    )

    _AUTO_ADVANCE_MS = 6000
    _FADE_MS = 220

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._index = 0
        self._dots: list[QPushButton] = []

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        card = QWidget()
        card.setObjectName("onboardingCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(32, 32, 32, 24)
        layout.setSpacing(14)
        outer_layout.addWidget(card)

        layout.addStretch(2)

        self._icon_label = QLabel()
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_label.setStyleSheet("background: transparent; border: none;")
        layout.addWidget(self._icon_label)

        self._title_label = QLabel()
        self._title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._title_label.setStyleSheet(
            f"background: transparent; border: none; "
            f"font-size: 19px; font-weight: 600; color: {ACTIVE_THEME.text_primary};"
        )
        layout.addWidget(self._title_label)

        self._desc_label = QLabel()
        self._desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._desc_label.setWordWrap(True)
        self._desc_label.setStyleSheet(
            f"background: transparent; border: none; "
            f"font-size: 13px; color: {ACTIVE_THEME.text_secondary};"
        )
        desc_row = QHBoxLayout()
        desc_row.addStretch(1)
        desc_row.addWidget(self._desc_label, stretch=3)
        desc_row.addStretch(1)
        layout.addLayout(desc_row)

        layout.addStretch(3)

        # -- Indicateurs (points cliquables) --
        dots_row = QHBoxLayout()
        dots_row.setSpacing(6)
        dots_row.addStretch(1)
        for slide_index in range(len(self._SLIDES)):
            dot = QPushButton()
            dot.setObjectName("onboardingDot")
            dot.setCheckable(True)
            dot.setCursor(Qt.CursorShape.PointingHandCursor)
            dot.clicked.connect(
                lambda checked=False, i=slide_index: self._go_to(i, restart_timer=True)
            )
            self._dots.append(dot)
            dots_row.addWidget(dot)
        dots_row.addStretch(1)
        layout.addLayout(dots_row)

        # -- Effet de fondu (transition entre diapositives) --
        self._opacity_effect = QGraphicsOpacityEffect(card)
        card.setGraphicsEffect(self._opacity_effect)
        self._fade_animation = QPropertyAnimation(self._opacity_effect, b"opacity", self)
        self._fade_animation.setDuration(self._FADE_MS)
        self._fade_animation.setEasingCurve(QEasingCurve.Type.InOutQuad)

        # -- Défilement automatique --
        self._timer = QTimer(self)
        self._timer.setInterval(self._AUTO_ADVANCE_MS)
        self._timer.timeout.connect(self._advance)

        self._render_slide(0)

    def showEvent(self, event) -> None:  # noqa: ANN001
        """Démarre le défilement automatique quand la page devient visible."""
        super().showEvent(event)
        self._timer.start()

    def hideEvent(self, event) -> None:  # noqa: ANN001
        """Coupe le défilement automatique quand la page est masquée."""
        super().hideEvent(event)
        self._timer.stop()

    def _advance(self) -> None:
        """Passe automatiquement à la diapositive suivante (boucle)."""
        self._go_to((self._index + 1) % len(self._SLIDES))

    def _go_to(self, index: int, restart_timer: bool = False) -> None:
        """
        Bascule vers la diapositive `index`, avec un léger fondu.

        Args:
            index: Index de la diapositive cible.
            restart_timer: Si True (navigation manuelle via un point),
                relance le minuteur d'auto-défilement à zéro.
        """
        if index == self._index:
            return
        self._index = index
        self._render_slide(index)
        if restart_timer:
            self._timer.start()

        self._fade_animation.stop()
        self._fade_animation.setStartValue(0.35)
        self._fade_animation.setEndValue(1.0)
        self._fade_animation.start()

    def _render_slide(self, index: int) -> None:
        """Met à jour l'icône, le titre et la description affichés."""
        icon_name, title_key, desc_key = self._SLIDES[index]
        self._icon_label.setPixmap(icon_pixmap(icon_name, ACTIVE_THEME.primary, 56))
        self._title_label.setText(tr(title_key))
        self._desc_label.setText(tr(desc_key))
        for dot_index, dot in enumerate(self._dots):
            dot.setChecked(dot_index == index)


# ==============================================================================
# Panneau "À propos"
# ==============================================================================

class AboutPanel(QWidget):
    """
    Contenu de la page "À propos" : logo, nom/version de l'application,
    description et signature de l'éditeur.
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        card = QWidget()
        card.setObjectName("onboardingCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(32, 40, 32, 28)
        layout.setSpacing(8)
        outer_layout.addWidget(card)

        layout.addStretch(1)

        # -- Logo --
        logo_label = QLabel()
        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_label.setStyleSheet("background: transparent; border: none;")
        logo_path = IMAGES_DIR / "logo_256.png"
        if logo_path.exists():
            logo_pixmap = QPixmap(str(logo_path)).scaled(
                96, 96,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            logo_label.setPixmap(logo_pixmap)
        layout.addWidget(logo_label)

        # -- Nom + version --
        title_label = QLabel(f"{APP_NAME} v{get_version_string()}")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet(
            f"background: transparent; border: none; "
            f"font-size: 19px; font-weight: 600; color: {ACTIVE_THEME.text_primary};"
        )
        layout.addWidget(title_label)

        # -- Description --
        desc_label = QLabel(tr("about.description"))
        desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet(
            f"background: transparent; border: none; "
            f"font-size: 13px; color: {ACTIVE_THEME.text_secondary};"
        )
        layout.addWidget(desc_label)

        # -- Technologies --
        tech_label = QLabel(tr("about.tech"))
        tech_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tech_label.setStyleSheet(
            f"background: transparent; border: none; "
            f"font-size: 12px; color: {ACTIVE_THEME.text_muted}; padding-top: 4px;"
        )
        layout.addWidget(tech_label)

        layout.addStretch(1)

        # -- Séparateur --
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet(f"background: transparent; color: {ACTIVE_THEME.border};")
        layout.addWidget(separator)

        # -- Signature de l'éditeur --
        signature_label = QLabel(tr("about.signature"))
        signature_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        signature_label.setStyleSheet(
            f"background: transparent; border: none; "
            f"font-size: 12px; color: {ACTIVE_THEME.text_secondary}; padding-top: 8px;"
        )
        layout.addWidget(signature_label)


# ==============================================================================
# Panneau "Paramètres"
# ==============================================================================

class SettingsPanel(QWidget):
    """
    Contenu de la page "Paramètres" : langue et thème de l'interface.

    Les préférences sont sauvegardées via AppSettings et appliquées au
    redémarrage suivant de l'application (pas de changement à chaud, pour
    éviter une interface à moitié retraduite/re-stylée).
    """

    def __init__(self, settings: AppSettings, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._settings = settings

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        card = QWidget()
        card.setObjectName("onboardingCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(32, 32, 32, 28)
        layout.setSpacing(14)
        outer_layout.addWidget(card)

        label_style = f"background: transparent; border: none; color: {ACTIVE_THEME.text_primary};"

        # -- Langue --
        language_row = QHBoxLayout()
        language_label = QLabel(tr("settings.language.label"))
        language_label.setStyleSheet(label_style)
        self.language_combo = QComboBox()
        for code, label in AVAILABLE_LANGUAGES.items():
            self.language_combo.addItem(label, userData=code)
        current_index = self.language_combo.findData(self._settings.get_language())
        if current_index >= 0:
            self.language_combo.setCurrentIndex(current_index)
        language_row.addWidget(language_label)
        language_row.addStretch(1)
        language_row.addWidget(self.language_combo)
        layout.addLayout(language_row)

        # -- Thème --
        theme_row = QHBoxLayout()
        theme_label = QLabel(tr("settings.theme.label"))
        theme_label.setStyleSheet(label_style)
        self.theme_combo = QComboBox()
        self.theme_combo.addItem(tr("settings.theme.dark"), userData="dark")
        self.theme_combo.addItem(tr("settings.theme.light"), userData="light")
        current_index = self.theme_combo.findData(self._settings.get_theme())
        if current_index >= 0:
            self.theme_combo.setCurrentIndex(current_index)
        theme_row.addWidget(theme_label)
        theme_row.addStretch(1)
        theme_row.addWidget(self.theme_combo)
        layout.addLayout(theme_row)

        layout.addSpacing(6)

        # -- Bouton Enregistrer --
        self.save_button = QPushButton(tr("settings.save_button"))
        self.save_button.setObjectName("convertButton")
        self.save_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_button.clicked.connect(self._save)
        layout.addWidget(self.save_button)

        # -- Note (redémarrage requis) --
        self.notice_label = QLabel("")
        self.notice_label.setWordWrap(True)
        self.notice_label.setStyleSheet(
            f"background: transparent; border: none; "
            f"color: {ACTIVE_THEME.text_secondary}; font-size: 12px; padding-top: 4px;"
        )
        layout.addWidget(self.notice_label)

        layout.addStretch(1)

    def _save(self) -> None:
        """Sauvegarde la langue et le thème choisis, puis affiche une note."""
        self._settings.set_language(self.language_combo.currentData())
        self._settings.set_theme(self.theme_combo.currentData())
        self._settings.sync()
        self.notice_label.setText(tr("settings.saved_notice"))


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
            self.status_message.emit(tr("log.analyzing"))

            self.progress_changed.emit(30)
            self.status_message.emit(tr("log.resizing"))

            result = self.converter.resize(
                self.input_path, self.output_path,
                self.width_px, self.height_px, self.dpi,
                maintain_aspect_ratio=self.keep_ratio,
            )

            self.progress_changed.emit(100)
            self.status_message.emit(tr("log.conversion_done"))
            self.finished_successfully.emit(
                tr(
                    "worker.success_details",
                    name=result.output_path.name,
                    width=result.width_px,
                    height=result.height_px,
                    dpi=result.dpi,
                    size=format_bytes(result.output_size_bytes),
                )
            )

        except ConversionError as exc:
            logger.error(f"Erreur de conversion : {exc}")
            self.failed.emit(tr("worker.error", message=exc))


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
        self.setStyleSheet(build_stylesheet(ACTIVE_THEME))

        # 2. Titre de la fenêtre
        self.setWindowTitle(tr("window.title"))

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

        # 8. Wrapper ImageMagick (accès bas niveau au binaire) + service de
        #    conversion. Optionnels : si ImageMagick n'est pas détecté, la
        #    fenêtre doit tout de même s'afficher (voir _check_imagemagick,
        #    déclenché juste après __init__) — seule la conversion réelle
        #    est bloquée, via le contrôle is_imagemagick_available() dans
        #    convert_file().
        self.imagemagick: Optional[ImageMagickWrapper] = None
        self.converter: Optional[FileConverter] = None
        try:
            self.imagemagick = ImageMagickWrapper()
            self.converter = FileConverter(imagemagick=self.imagemagick)
        except ImageMagickNotFoundError:
            pass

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

        # Appliquer le contenu de la page initiale ("accueil") : _switch_page
        # ne fait rien si on lui demande la page déjà active, donc ce premier
        # affichage doit être déclenché explicitement ici.
        self._apply_page_content(self._current_page)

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
        separator.setStyleSheet(f"color: {ACTIVE_THEME.border};")
        self.sidebar_layout.addWidget(separator)

        # Espacement
        self.sidebar_layout.addSpacing(8)

        # --- Définition des pages de la sidebar ---
        sidebar_pages = [
            ("accueil",       "home",     tr("sidebar.accueil")),
            ("convertisseur", "convert",  tr("sidebar.convertisseur")),
            ("historique",    "history",  tr("sidebar.historique")),
            ("parametres",    "settings", tr("sidebar.parametres")),
            ("apropos",       "info",     tr("sidebar.apropos")),
        ]

        # Dictionnaire pour stocker les boutons (accès rapide)
        self._sidebar_buttons: dict[str, QPushButton] = {}

        for page_id, icon_name, label in sidebar_pages:
            button = QPushButton(f"  {label}")
            button.setIcon(icon(icon_name, ACTIVE_THEME.text_primary, 18))
            button.setIconSize(icon_size(18))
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
        self.preview_title = QLabel(tr("preview.title"))
        self.preview_title.setObjectName("sectionTitle")
        self.preview_container_layout.addWidget(self.preview_title)

        # -- Zone de glisser-déposer --
        self.drop_zone = DropZone()
        self.preview_container_layout.addWidget(self.drop_zone)

        # -- Label d'aperçu de l'image --
        self.preview_label = QLabel(tr("preview.no_file"))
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

        # -- Diaporama d'accueil (visible uniquement sur la page Accueil) --
        self.onboarding_carousel = OnboardingCarousel()
        self.preview_container_layout.addWidget(self.onboarding_carousel, stretch=1)
        self.onboarding_carousel.setVisible(False)

        # -- Panneau "À propos" (visible uniquement sur cette page) --
        self.about_panel = AboutPanel()
        self.preview_container_layout.addWidget(self.about_panel, stretch=1)
        self.about_panel.setVisible(False)

        # -- Panneau "Paramètres" (visible uniquement sur cette page) --
        self.settings_panel = SettingsPanel(self.settings)
        self.preview_container_layout.addWidget(self.settings_panel, stretch=1)
        self.settings_panel.setVisible(False)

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
        params_title = QLabel(tr("params.title"))
        params_title.setObjectName("sectionTitle")
        self.right_panel_layout.addWidget(params_title)

        # -- Sélecteur de mode (Générique / KDP intérieur / KDP couverture) --
        mode_row = QHBoxLayout()
        mode_row.addWidget(QLabel(tr("params.mode.label")))
        self.mode_combo = QComboBox()
        self.mode_combo.addItem(tr("params.mode.generic"), userData="generic")
        self.mode_combo.addItem(tr("params.mode.kdp_interior"), userData="kdp_interior")
        self.mode_combo.addItem(tr("params.mode.kdp_cover"), userData="kdp_cover")
        mode_row.addWidget(self.mode_combo)
        self.right_panel_layout.addLayout(mode_row)

        # -- Champs spécifiques au mode KDP (masqués en mode Générique) --
        self.kdp_fields_widget = QWidget()
        kdp_fields_layout = QVBoxLayout(self.kdp_fields_widget)
        kdp_fields_layout.setContentsMargins(0, 0, 0, 0)
        kdp_fields_layout.setSpacing(10)

        self.trim_size_row = QWidget()
        trim_size_layout = QHBoxLayout(self.trim_size_row)
        trim_size_layout.setContentsMargins(0, 0, 0, 0)
        trim_size_layout.addWidget(QLabel(tr("params.trim_size.label")))
        self.trim_size_combo = QComboBox()
        for trim_key in sorted(KDP_TRIM_SIZES.keys()):
            self.trim_size_combo.addItem(KDP_TRIM_SIZES[trim_key].label, userData=trim_key)
        default_trim_index = self.trim_size_combo.findData(DEFAULT_TRIM_SIZE_KEY)
        if default_trim_index >= 0:
            self.trim_size_combo.setCurrentIndex(default_trim_index)
        trim_size_layout.addWidget(self.trim_size_combo)
        kdp_fields_layout.addWidget(self.trim_size_row)

        self.bleed_row = QWidget()
        bleed_layout = QHBoxLayout(self.bleed_row)
        bleed_layout.setContentsMargins(0, 0, 0, 0)
        self.bleed_checkbox = QCheckBox(tr("params.bleed.label"))
        bleed_layout.addWidget(self.bleed_checkbox)
        kdp_fields_layout.addWidget(self.bleed_row)

        self.page_count_row = QWidget()
        page_count_layout = QHBoxLayout(self.page_count_row)
        page_count_layout.setContentsMargins(0, 0, 0, 0)
        page_count_layout.addWidget(QLabel(tr("params.page_count.label")))
        self.page_count_spin = QSpinBox()
        self.page_count_spin.setRange(MIN_PAGE_COUNT, MAX_PAGE_COUNT_BW)
        self.page_count_spin.setValue(MIN_PAGE_COUNT)
        page_count_layout.addWidget(self.page_count_spin)
        kdp_fields_layout.addWidget(self.page_count_row)

        self.paper_type_row = QWidget()
        paper_type_layout = QHBoxLayout(self.paper_type_row)
        paper_type_layout.setContentsMargins(0, 0, 0, 0)
        paper_type_layout.addWidget(QLabel(tr("params.paper_type.label")))
        self.paper_type_combo = QComboBox()
        self.paper_type_combo.addItem(tr("params.paper_type.white"), userData=PaperType.WHITE)
        self.paper_type_combo.addItem(tr("params.paper_type.cream"), userData=PaperType.CREAM)
        self.paper_type_combo.addItem(
            tr("params.paper_type.color_standard"), userData=PaperType.COLOR
        )
        self.paper_type_combo.addItem(
            tr("params.paper_type.color_premium"), userData=PaperType.COLOR_PREMIUM
        )
        paper_type_layout.addWidget(self.paper_type_combo)
        kdp_fields_layout.addWidget(self.paper_type_row)

        self.right_panel_layout.addWidget(self.kdp_fields_widget)
        self.kdp_fields_widget.setVisible(False)

        # -- Dimensions calculées (mode KDP uniquement) --
        self.kdp_dimensions_label = QLabel("")
        self.kdp_dimensions_label.setObjectName("fileInfoLabel")
        self.kdp_dimensions_label.setWordWrap(True)
        self.right_panel_layout.addWidget(self.kdp_dimensions_label)
        self.kdp_dimensions_label.setVisible(False)

        # -- Grille de paramètres (largeur/hauteur/DPI/proportions) --
        # En mode KDP, ces champs sont désactivés et recalculés automatiquement
        # (voir _on_kdp_params_changed) plutôt que saisis manuellement.
        grid_layout = QVBoxLayout()
        grid_layout.setSpacing(10)

        # Largeur
        width_layout = QHBoxLayout()
        width_layout.addWidget(QLabel(tr("params.width")))
        self.width_spin = QSpinBox()
        self.width_spin.setRange(1, 10000)
        self.width_spin.setValue(1200)
        self.width_spin.setSuffix(" px")
        width_layout.addWidget(self.width_spin)
        grid_layout.addLayout(width_layout)

        # Hauteur
        height_layout = QHBoxLayout()
        height_layout.addWidget(QLabel(tr("params.height")))
        self.height_spin = QSpinBox()
        self.height_spin.setRange(1, 10000)
        self.height_spin.setValue(1800)
        self.height_spin.setSuffix(" px")
        height_layout.addWidget(self.height_spin)
        grid_layout.addLayout(height_layout)

        # DPI
        dpi_layout = QHBoxLayout()
        dpi_layout.addWidget(QLabel(tr("params.dpi")))
        self.dpi_spin = QSpinBox()
        self.dpi_spin.setRange(72, 1200)
        self.dpi_spin.setValue(DEFAULT_DPI)
        self.dpi_spin.setSuffix(" DPI")
        dpi_layout.addWidget(self.dpi_spin)
        grid_layout.addLayout(dpi_layout)

        # Checkbox : Maintenir les proportions
        self.keep_aspect_checkbox = QCheckBox(tr("params.keep_ratio"))
        self.keep_aspect_checkbox.setChecked(True)
        grid_layout.addWidget(self.keep_aspect_checkbox)

        self.right_panel_layout.addLayout(grid_layout)

        # Espace extensible
        self.right_panel_layout.addStretch(1)

        # -- Bouton Convertir --
        self.convert_button = QPushButton("  " + tr("params.convert_button"))
        self.convert_button.setIcon(icon("convert", ACTIVE_THEME.text_on_primary, 16))
        self.convert_button.setIconSize(icon_size(16))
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
    # Mode de conversion (Générique / KDP intérieur / KDP couverture)
    # ------------------------------------------------------------------

    def _on_mode_changed(self) -> None:
        """
        Réagit au changement de mode : affiche/masque les champs KDP
        pertinents et verrouille/libère largeur, hauteur, DPI et
        "maintenir les proportions" (calculés automatiquement en mode KDP,
        saisis librement en mode Générique).
        """
        mode = self.mode_combo.currentData()
        is_kdp = mode in ("kdp_interior", "kdp_cover")
        is_cover = mode == "kdp_cover"

        self.kdp_fields_widget.setVisible(is_kdp)
        self.trim_size_row.setVisible(is_kdp)
        self.bleed_row.setVisible(is_kdp and not is_cover)
        self.page_count_row.setVisible(is_cover)
        self.paper_type_row.setVisible(is_cover)
        self.kdp_dimensions_label.setVisible(is_kdp)

        self.width_spin.setEnabled(not is_kdp)
        self.height_spin.setEnabled(not is_kdp)
        self.dpi_spin.setEnabled(not is_kdp)
        self.keep_aspect_checkbox.setEnabled(not is_kdp)

        if is_kdp:
            self.keep_aspect_checkbox.setChecked(False)
            self.dpi_spin.setValue(DEFAULT_DPI)
            self._on_kdp_params_changed()

    def _on_kdp_params_changed(self, *_args: object) -> None:
        """
        Recalcule largeur/hauteur (en pixels) à partir des paramètres KDP
        actuels (format de trim, fond perdu, pages, papier) et met à jour
        les champs largeur/hauteur ainsi que le label de dimensions.

        Args:
            *_args: paramètres ignorés — signature compatible avec les
                signaux Qt qui transmettent leur nouvelle valeur
                (currentIndexChanged, toggled, valueChanged...).
        """
        mode = self.mode_combo.currentData()
        if mode not in ("kdp_interior", "kdp_cover"):
            return

        trim_size_key = self.trim_size_combo.currentData()
        calculator = KDPCalculator(dpi=DEFAULT_DPI)

        try:
            if mode == "kdp_cover":
                paper_type = self.paper_type_combo.currentData()
                page_count = self.page_count_spin.value()
                cover = calculator.calculate_cover_dimensions(
                    trim_size_key, page_count, paper_type
                )
                width_px, height_px = cover.total_width_px, cover.total_height_px
                self.kdp_dimensions_label.setText(
                    tr(
                        "params.kdp_dimensions.cover",
                        width_px=cover.total_width_px,
                        height_px=cover.total_height_px,
                        width_in=cover.total_width_in,
                        height_in=cover.total_height_in,
                        spine_in=cover.spine.inches,
                        spine_px=cover.spine.pixels,
                    )
                )
            else:
                apply_bleed = self.bleed_checkbox.isChecked()
                interior = calculator.calculate_interior_dimensions(
                    trim_size_key, apply_bleed=apply_bleed
                )
                width_px, height_px = interior.width_px, interior.height_px
                self.kdp_dimensions_label.setText(
                    tr(
                        "params.kdp_dimensions.interior",
                        width_px=interior.width_px,
                        height_px=interior.height_px,
                        width_in=interior.width_px / DEFAULT_DPI,
                        height_in=interior.height_px / DEFAULT_DPI,
                    )
                )
        except CalculationError as exc:
            self.kdp_dimensions_label.setText(tr("params.kdp_error", message=exc))
            return

        # Reflète les dimensions calculées dans largeur/hauteur (désactivés
        # à l'écran, mais lus tels quels par convert_file()).
        self.width_spin.blockSignals(True)
        self.height_spin.blockSignals(True)
        self.width_spin.setValue(width_px)
        self.height_spin.setValue(height_px)
        self.width_spin.blockSignals(False)
        self.height_spin.blockSignals(False)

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
        log_title = QLabel(tr("log.title"))
        log_title.setObjectName("sectionTitle")
        self.content_layout.addWidget(log_title)

        # -- Zone de texte des logs --
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMinimumHeight(100)
        self.log_output.setMaximumHeight(160)
        self.log_output.setPlaceholderText(tr("log.placeholder"))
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
                self, tr("dialog.select_file.title"),
                filter=INPUT_FILE_FILTER,
            )
            if not file_path_str:
                return
            file_path = Path(file_path_str)

        # Valider l'extension
        if file_path.suffix.lower() not in SUPPORTED_INPUT_EXTENSIONS:
            QMessageBox.warning(
                self, tr("dropzone.unsupported_format.title"),
                tr(
                    "dropzone.unsupported_format.text",
                    suffix=file_path.suffix,
                    formats=", ".join(SUPPORTED_INPUT_EXTENSIONS),
                ),
            )
            return

        # Mettre à jour l'état
        self.selected_file = file_path
        self.convert_button.setEnabled(True)
        self.status_label.setText("")
        self.append_log(tr("log.file_selected", name=file_path.name))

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
                self.preview_label.setText(tr("preview.cannot_load"))
        else:
            # PDF : pas d'aperçu direct
            self.preview_label.setText(tr("preview.pdf_selected"))

        # --- Informations détaillées ---
        self.file_info_label.setText(
            tr(
                "preview.info",
                name=file_path.name,
                dimensions=dimensions_str,
                resolution=dpi_str,
                size=size_str,
            )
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
            QMessageBox.warning(self, tr("dialog.no_file.title"), tr("dialog.no_file.text"))
            return

        if not is_imagemagick_available():
            QMessageBox.critical(
                self, tr("dialog.imagemagick_required_convert.title"),
                tr("dialog.imagemagick_required_convert.text"),
            )
            return

        # Boîte de dialogue pour choisir l'emplacement de sortie
        suggested_name = f"{safe_stem(self.selected_file)}_resized"
        output_path_str, selected_filter = QFileDialog.getSaveFileName(
            self, tr("dialog.save_as.title"),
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
        self.status_label.setText(tr("status.conversion_in_progress"))
        self.append_log(tr("log.conversion_start", name=output_path.name))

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
            message: Message texte à afficher.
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
        self.append_log(f"{tr('log.tag_error')} {error_message}")
        self.status_label.setText(tr("status.error", message=error_message))
        self.progress_bar.setValue(0)
        self.convert_button.setEnabled(self.selected_file is not None)

        QMessageBox.critical(self, tr("dialog.error.title"), error_message)

    def show_success(self, success_message: str) -> None:
        """
        Affiche un message de succès dans le panneau de logs et la
        barre de statut.

        Args:
            success_message: Description du résultat réussi.
        """
        logger.info(success_message)
        self.append_log(f"{tr('log.tag_ok')} {success_message}")
        self.status_label.setText(success_message)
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
        self._apply_page_content(page_id)

    def _apply_page_content(self, page_id: str) -> None:
        """
        Affiche/masque les sections du panneau central et met à jour leur
        contenu selon la page active. Appelée à chaque navigation, ainsi
        qu'une fois au démarrage pour la page initiale ("accueil").

        Args:
            page_id: Identifiant de la page à afficher.
        """
        is_converter = page_id == "convertisseur"
        is_accueil = page_id == "accueil"
        is_apropos = page_id == "apropos"
        is_parametres = page_id == "parametres"
        uses_generic_display = not (is_accueil or is_apropos or is_parametres)

        self.preview_container.setVisible(True)
        self.right_panel.setVisible(is_converter)
        self.drop_zone.setVisible(is_converter)
        self.preview_title.setVisible(uses_generic_display)
        self.preview_label.setVisible(uses_generic_display)
        self.file_info_label.setVisible(uses_generic_display)
        self.onboarding_carousel.setVisible(is_accueil)
        self.about_panel.setVisible(is_apropos)
        self.settings_panel.setVisible(is_parametres)
        self.log_output.setVisible(True)

        # Pages spéciales
        if page_id == "historique":
            self.preview_label.setText(tr("history.placeholder"))
            self.file_info_label.setText("")
        elif is_converter:
            # Restaure l'aperçu du fichier en cours (ou l'état vide) après
            # être revenu d'une autre page.
            if self.selected_file:
                self.update_preview(self.selected_file)
            else:
                self.preview_label.setText(tr("preview.no_file"))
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

        # Mode de conversion (Générique / KDP intérieur / KDP couverture)
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        self.trim_size_combo.currentIndexChanged.connect(self._on_kdp_params_changed)
        self.bleed_checkbox.toggled.connect(self._on_kdp_params_changed)
        self.page_count_spin.valueChanged.connect(self._on_kdp_params_changed)
        self.paper_type_combo.currentIndexChanged.connect(self._on_kdp_params_changed)

        # Applique l'état initial (mode "Générique" par défaut)
        self._on_mode_changed()

    # ------------------------------------------------------------------
    # Vérifications au démarrage
    # ------------------------------------------------------------------

    def _check_imagemagick(self) -> None:
        """
        Vérifie la présence d'ImageMagick sur le système au démarrage.
        Affiche une boîte de dialogue de téléchargement si absent.
        """
        if is_imagemagick_available():
            logger.info("ImageMagick détecté sur le système")
            self.append_log(f"{tr('log.tag_ok')} {tr('log.imagemagick_detected')}")
        else:
            logger.warning("ImageMagick introuvable sur le système")
            self.append_log(f"{tr('log.tag_warning')} {tr('log.imagemagick_missing')}")
            self._show_imagemagick_download_dialog()

    def _check_updates(self) -> None:
        """
        Vérifie asynchronement si une nouvelle version de SkyResize
        est disponible via le UpdateManager.
        """
        try:
            if self.settings.get_update_check_enabled():
                logger.debug("Vérification des mises à jour...")
                self.append_log(tr("log.checking_updates"))

                result = self.update_manager.check_for_updates(force=False)

                if result.error:
                    logger.debug(f"Vérification des mises à jour : {result.error}")
                elif result.update_available and result.update_info:
                    skipped = self.update_manager.get_skipped_version()
                    if result.update_info.version_str != skipped:
                        logger.info(f"Mise à jour disponible : {result.update_info.version_str}")
                        self.append_log(
                            tr("log.update_available", version=result.update_info.version_str)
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
            changelog_text = tr("dialog.update_available.changelog_header") + "\n".join(
                f"• {item}" for item in update_info.changelog
            )

        dialog = QMessageBox(self)
        dialog.setWindowTitle(tr("dialog.update_available.title"))
        dialog.setIconPixmap(icon_pixmap("update", ACTIVE_THEME.primary, 48))
        dialog.setText(
            tr(
                "dialog.update_available.text",
                current_version=get_version_string(),
                new_version=update_info.version_str,
                release_date=update_info.release_date,
                changelog=changelog_text,
            )
        )
        download_button = dialog.addButton(
            tr("dialog.update_available.download_button"), QMessageBox.ButtonRole.AcceptRole
        )
        skip_button = dialog.addButton(
            tr("dialog.update_available.skip_button"), QMessageBox.ButtonRole.RejectRole
        )
        later_button = dialog.addButton(
            tr("dialog.update_available.later_button"), QMessageBox.ButtonRole.DestructiveRole
        )
        dialog.setDefaultButton(download_button)

        dialog.exec()

        if dialog.clickedButton() == download_button:
            import webbrowser
            webbrowser.open(update_info.download_url)
            self.append_log(
                tr("log.update_redirect", version=update_info.version_str)
            )
        elif dialog.clickedButton() == skip_button:
            self.update_manager.skip_version(update_info.version_str)
            self.append_log(tr("log.update_skipped", version=update_info.version_str))

    def _show_imagemagick_download_dialog(self) -> None:
        """
        Affiche une boîte de dialogue invitant l'utilisateur à télécharger
        ImageMagick si le binaire n'est pas détecté.
        """
        dialog = QMessageBox(self)
        dialog.setWindowTitle(tr("dialog.imagemagick_missing.title"))
        dialog.setIconPixmap(icon_pixmap("warning", ACTIVE_THEME.accent_warning, 48))
        dialog.setText(tr("dialog.imagemagick_missing.text"))
        dialog.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        dialog.setDefaultButton(QMessageBox.StandardButton.Yes)

        if dialog.exec() == QMessageBox.StandardButton.Yes:
            import webbrowser
            webbrowser.open(get_detector().download_url)
            self.append_log(tr("log.imagemagick_redirect"))


def launch_gui() -> int:
    """
    Lance l'application graphique SkyResize-Windows.

    Returns:
        int: code de sortie de l'application Qt.
    """
    app = QApplication.instance() or QApplication([])

    if LOGO_PATH.exists():
        app.setWindowIcon(QIcon(str(LOGO_PATH)))

    # Charge la langue sauvegardée avant de construire la moindre fenêtre :
    # tous les tr() appelés pendant la construction de MainWindow doivent
    # déjà voir la bonne langue active.
    set_language(AppSettings().get_language())

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    launch_gui()
            
