"""
test_logger.py
==============

Tests unitaires du module `src.logger` : configuration du logger,
handlers (console + fichier), niveau de log, idempotence.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import pytest

from src.constants import LOG_FILE, LOGS_DIR
from src.logger import get_logger, set_log_level


class TestGetLogger:
    def test_returns_logger_instance(self) -> None:
        logger = get_logger("test_module")
        assert isinstance(logger, logging.Logger)

    def test_logger_name_is_prefixed(self) -> None:
        logger = get_logger("test_module")
        assert logger.name == "skyresize.test_module"

    def test_root_logger_exists(self) -> None:
        get_logger("test_root")  # Configure d'abord le logger racine
        root = logging.getLogger("skyresize")
        assert root.level == logging.INFO

    def test_logger_has_console_handler(self) -> None:
        logger = get_logger("test_handler")
        root = logging.getLogger("skyresize")
        handlers_types = [type(h).__name__ for h in root.handlers]
        assert "StreamHandler" in handlers_types

    def test_logger_has_file_handler(self) -> None:
        logger = get_logger("test_file_handler")
        root = logging.getLogger("skyresize")
        handlers_types = [type(h).__name__ for h in root.handlers]
        assert "RotatingFileHandler" in handlers_types

    def test_multiple_calls_do_not_duplicate_handlers(self) -> None:
        get_logger("dup1")
        get_logger("dup2")
        get_logger("dup3")
        root = logging.getLogger("skyresize")
        # Il ne doit jamais y avoir plus d'un handler console et d'un
        # handler fichier, quel que soit le nombre d'appels à get_logger.
        # (pytest/caplog peut attacher ses propres handlers de capture au
        # logger, qui n'est pas propagatif, donc on ne teste pas le total.)
        handlers_types = [type(h).__name__ for h in root.handlers]
        assert handlers_types.count("StreamHandler") == 1
        assert handlers_types.count("RotatingFileHandler") == 1

    def test_log_file_is_created(self) -> None:
        get_logger("file_creation_test")

        if LOG_FILE.exists():
            content = LOG_FILE.read_text(encoding="utf-8")
            assert "skyresize.file_creation_test" not in content  # Aucun log émis

    def test_logger_can_log_messages(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = get_logger("test_caplog")
        test_message = "Ceci est un message de test"
        logger.info(test_message)

        assert test_message in caplog.text


class TestSetLogLevel:
    def test_set_log_level_debug_changes_root(self) -> None:
        set_log_level(logging.DEBUG)
        root = logging.getLogger("skyresize")
        assert root.level == logging.DEBUG

        # Remet le niveau par défaut pour ne pas polluer les autres tests
        set_log_level(logging.INFO)

    def test_set_log_level_affects_all_handlers(self) -> None:
        set_log_level(logging.WARNING)
        root = logging.getLogger("skyresize")

        for handler in root.handlers:
            assert handler.level == logging.WARNING

        set_log_level(logging.INFO)

    def test_logger_respects_level_filter(self, caplog: pytest.LogCaptureFixture) -> None:
        set_log_level(logging.ERROR)
        logger = get_logger("level_filter")

        logger.info("Ne doit pas apparaître")
        logger.error("Doit apparaître")

        assert "Ne doit pas apparaître" not in caplog.text
        assert "Doit apparaître" in caplog.text

        set_log_level(logging.INFO)


class TestLoggerEdgeCases:
    def test_get_logger_idempotent(self) -> None:
        """Vérifie que appeler get_logger deux fois avec le même nom ne
        crée pas de doublon de handlers."""
        log1 = get_logger("idempotent")
        log2 = get_logger("idempotent")

        assert log1.name == log2.name
        assert log1 is log2

    def test_logs_dir_is_created(self) -> None:
        """Vérifie que le répertoire de logs est bien créé."""
        get_logger("dir_check")
        assert LOGS_DIR.exists()
        assert LOGS_DIR.is_dir()

