"""
logger.py — Configuration centralisée de la journalisation (logging).

Expose :
    - get_logger(name)   -> logger enfant de "skyresize"
    - set_log_level(lvl) -> modification dynamique du niveau
    - LogSignal          -> signal Qt pour rediriger les logs vers l'UI
"""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

from src.config import LOG_FILE, LOGS_DIR


# ==============================================================================
# Configuration
# ==============================================================================

_LOG_FORMAT: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT: str = "%Y-%m-%d %H:%M:%S"
_MAX_LOG_SIZE_BYTES: int = 5 * 1024 * 1024  # 5 Mo
_BACKUP_COUNT: int = 3
_DEFAULT_LEVEL: int = logging.INFO

_CONFIGURED: bool = False


class LogSignalHandler(logging.Handler):
    """
    Handler de logging personnalisé qui stocke les derniers messages pour
    affichage dans l'interface graphique (logs en temps réel).

    L'UI peut s'abonner via `self.records` pour récupérer les logs.
    """

    def __init__(self, level: int = logging.INFO) -> None:
        super().__init__(level)
        self.records: list[logging.LogRecord] = []
        self._max_records: int = 500

    def emit(self, record: logging.LogRecord) -> None:
        """Ajoute un enregistrement et tronque si nécessaire."""
        self.records.append(record)
        if len(self.records) > self._max_records:
            self.records = self.records[-self._max_records:]

    def get_formatted_records(self, count: int = 100) -> list[str]:
        """Retourne les N derniers messages formatés."""
        recent = self.records[-count:]
        formatter = logging.Formatter(fmt=_LOG_FORMAT, datefmt=_DATE_FORMAT)
        return [formatter.format(r) for r in recent]


def _ensure_log_directory(directory: Path) -> None:
    """Crée le répertoire de logs s'il n'existe pas."""
    try:
        directory.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass  # Échec silencieux : on logge sur console uniquement


def _configure_root_logger(level: int = _DEFAULT_LEVEL) -> None:
    """
    Configure le logger racine "skyresize" avec :
      - Handler console (stdout)
      - Handler fichier tournant (RotatingFileHandler)
      - Handler signal (LogSignalHandler) pour l'UI
    """
    global _CONFIGURED

    if _CONFIGURED:
        return

    _ensure_log_directory(LOGS_DIR)

    root_logger = logging.getLogger("skyresize")
    root_logger.setLevel(level)
    root_logger.propagate = False

    formatter = logging.Formatter(fmt=_LOG_FORMAT, datefmt=_DATE_FORMAT)

    # Console
    console_handler = logging.StreamHandler(stream=sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(level)
    root_logger.addHandler(console_handler)

    # Fichier (rotation)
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
    except OSError:
        pass  # Pas de fichier => console uniquement

    # Signal pour l'UI
    signal_handler = LogSignalHandler(level=level)
    root_logger.addHandler(signal_handler)

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """
    Retourne un logger enfant du logger racine "skyresize".

    Args:
        name: Nom du module (généralement __name__).

    Returns:
        logging.Logger: instance configurée.
    """
    _configure_root_logger()
    return logging.getLogger(f"skyresize.{name}")


def set_log_level(level: int) -> None:
    """
    Modifie dynamiquement le niveau de log de toute l'application.

    Args:
        level: logging.DEBUG, logging.INFO, etc.
    """
    root_logger = logging.getLogger("skyresize")
    root_logger.setLevel(level)
    for handler in root_logger.handlers:
        handler.setLevel(level)


def get_log_handler() -> Optional[LogSignalHandler]:
    """
    Récupère le LogSignalHandler (pour connexion à l'interface UI).

    Returns:
        LogSignalHandler ou None si pas encore configuré.
    """
    root_logger = logging.getLogger("skyresize")
    for handler in root_logger.handlers:
        if isinstance(handler, LogSignalHandler):
            return handler
    return None

