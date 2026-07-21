"""
logger.py
=========

Configuration centralisée du système de journalisation (logging) de
SkyResize.

Ce module expose une fonction unique `get_logger()` qui doit être utilisée
par tous les autres modules du projet pour obtenir une instance de logger
correctement configurée (sortie console + fichier tournant).

Exemple d'utilisation :
    from src.logger import get_logger

    logger = get_logger(__name__)
    logger.info("Traitement démarré")
    logger.error("Une erreur est survenue", exc_info=True)
"""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from src.constants import LOG_FILE, LOGS_DIR

# ==============================================================================
# Configuration
# ==============================================================================

# Format des messages de log.
_LOG_FORMAT: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT: str = "%Y-%m-%d %H:%M:%S"

# Taille maximale d'un fichier de log avant rotation (5 Mo).
_MAX_LOG_SIZE_BYTES: int = 5 * 1024 * 1024

# Nombre de fichiers de sauvegarde conservés lors de la rotation.
_BACKUP_COUNT: int = 3

# Niveau de log par défaut (peut être surchargé via set_log_level()).
_DEFAULT_LEVEL: int = logging.INFO

# Garde-fou : évite de reconfigurer plusieurs fois le logger racine
# de l'application si get_logger() est appelé plusieurs fois.
_CONFIGURED: bool = False


def _ensure_log_directory(directory: Path) -> None:
    """
    Crée le répertoire de logs s'il n'existe pas déjà.

    Args:
        directory: Chemin du répertoire à créer.
    """
    directory.mkdir(parents=True, exist_ok=True)


def _configure_root_logger(level: int = _DEFAULT_LEVEL) -> None:
    """
    Configure le logger racine "skyresize" avec deux handlers :
        - un handler console (stdout), pour un retour immédiat à l'utilisateur
        - un handler fichier tournant (RotatingFileHandler), pour la
          conservation d'un historique complet des exécutions.

    Cette fonction est idempotente : les appels suivant le premier sont des
    no-ops, ce qui évite à la fois les doublons de handlers et le retrait
    de handlers ajoutés entre-temps par un tiers (ex: pytest/caplog).

    Args:
        level: Niveau de log global (ex: logging.DEBUG, logging.INFO).
    """
    global _CONFIGURED

    if _CONFIGURED:
        return

    _ensure_log_directory(LOGS_DIR)

    root_logger = logging.getLogger("skyresize")

    # Nettoie d'éventuels handlers résiduels avant la configuration initiale
    root_logger.handlers.clear()

    root_logger.setLevel(level)
    root_logger.propagate = False

    formatter = logging.Formatter(fmt=_LOG_FORMAT, datefmt=_DATE_FORMAT)

    # --- Handler console -----------------------------------------------
    console_handler = logging.StreamHandler(stream=sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(level)
    root_logger.addHandler(console_handler)

    # --- Handler fichier (avec rotation) --------------------------------
    try:
        file_handler = RotatingFileHandler(
            filename=str(LOG_FILE),
            maxBytes=_MAX_LOG_SIZE_BYTES,
            backupCount=_BACKUP_COUNT,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)
        file_handler.setLevel(level)
        root_logger.addHandler(file_handler)
    except OSError as exc:
        # Si le fichier de log ne peut pas être créé (droits, disque plein,
        # etc.), on continue avec uniquement la sortie console plutôt que
        # de faire planter l'application.
        console_handler.emit(
            logging.LogRecord(
                name="skyresize.logger",
                level=logging.WARNING,
                pathname=__file__,
                lineno=0,
                msg=f"Impossible de créer le fichier de log ({exc}). "
                    f"Journalisation console uniquement.",
                args=(),
                exc_info=None,
            )
        )

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """
    Retourne un logger enfant du logger racine "skyresize", correctement
    configuré (console + fichier).

    Args:
        name: Nom du module appelant (généralement `__name__`).

    Returns:
        logging.Logger: instance de logger prête à l'emploi.

    Example:
        >>> logger = get_logger(__name__)
        >>> logger.info("SkyResize démarré")
    """
    _configure_root_logger()
    return logging.getLogger(f"skyresize.{name}")


def set_log_level(level: int) -> None:
    """
    Modifie dynamiquement le niveau de log de l'application (utile pour
    activer le mode verbeux/debug depuis le CLI, ex: --verbose).

    Args:
        level: Nouveau niveau de log (logging.DEBUG, logging.INFO, etc.).
    """
    root_logger = logging.getLogger("skyresize")
    root_logger.setLevel(level)
    for handler in root_logger.handlers:
        handler.setLevel(level)
