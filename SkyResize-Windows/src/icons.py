"""
icons.py — Icônes vectorielles custom de SkyResize-Windows.

Remplace les emoji Unicode (rendu incohérent/moche selon la police système,
en particulier sur Windows) par un petit jeu d'icônes SVG dessinées pour
l'application, chargées depuis assets/icons/ et teintées dynamiquement pour
coller au thème (voir src/config.DARK_THEME).

Utilisation :
    from src.icons import icon, icon_pixmap

    button.setIcon(icon("convert", color=DARK_THEME.text_primary))
    dialog.setIconPixmap(icon_pixmap("warning", color=DARK_THEME.accent_warning, size=48))
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from src.config import ICONS_DIR

# Cache des pixmaps déjà rendus/teintés, indexé par (nom, couleur, taille).
_PIXMAP_CACHE: dict[tuple[str, str, int], QPixmap] = {}


def icon_pixmap(name: str, color: str, size: int = 20) -> QPixmap:
    """
    Rend l'icône SVG `name` (assets/icons/{name}.svg) en QPixmap teinté.

    Args:
        name: Nom du fichier SVG sans extension (ex: "home", "check").
        color: Couleur de remplissage finale (ex: "#e2e4f0").
        size: Taille du pixmap carré généré, en pixels.

    Returns:
        QPixmap: pixmap transparent de `size`x`size`, teinté en `color`.
        Un pixmap vide (mais valide) est retourné si le fichier SVG est
        introuvable, pour ne jamais faire planter l'interface pour un
        simple souci d'icône.
    """
    key = (name, color, size)
    cached = _PIXMAP_CACHE.get(key)
    if cached is not None:
        return cached

    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    svg_path = ICONS_DIR / f"{name}.svg"
    if svg_path.exists():
        renderer = QSvgRenderer(str(svg_path))
        if renderer.isValid():
            painter = QPainter(pixmap)
            renderer.render(painter)
            # Réutilise la forme (canal alpha) rendue par le SVG et la
            # remplit uniformément avec la couleur du thème demandée.
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
            painter.fillRect(pixmap.rect(), QColor(color))
            painter.end()

    _PIXMAP_CACHE[key] = pixmap
    return pixmap


def icon(name: str, color: str, size: int = 20) -> QIcon:
    """Raccourci retournant un QIcon prêt pour setIcon() / setWindowIcon()."""
    return QIcon(icon_pixmap(name, color, size))


def icon_size(size: int = 20) -> QSize:
    """Raccourci pratique pour appairer avec setIconSize()."""
    return QSize(size, size)
