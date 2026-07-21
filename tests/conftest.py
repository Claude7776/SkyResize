"""
conftest.py
===========

Configuration globale pytest pour le projet SkyResize.

Force la plateforme Qt en mode "offscreen" avant tout import de PySide6,
afin que les tests GUI (`test_gui.py`) puissent s'exécuter sur des
machines sans serveur d'affichage (CI, conteneurs, serveurs headless).
"""

from __future__ import annotations

import logging
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(autouse=True)
def _reset_skyresize_log_level() -> None:
    """
    Remet le niveau du logger "skyresize" à INFO après chaque test.

    Le logger racine de l'application est un singleton process-wide
    (voir src/logger.py) : un test qui invoque `--verbose` (donc
    `set_log_level(logging.DEBUG)`) sans le remettre à INFO pollue tous
    les tests suivants de la session.
    """
    yield
    logging.getLogger("skyresize").setLevel(logging.INFO)
