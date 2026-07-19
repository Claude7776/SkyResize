"""
conftest.py
===========

Configuration globale pytest pour le projet SkyResize.

Force la plateforme Qt en mode "offscreen" avant tout import de PySide6,
afin que les tests GUI (`test_gui.py`) puissent s'exécuter sur des
machines sans serveur d'affichage (CI, conteneurs, serveurs headless).
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
