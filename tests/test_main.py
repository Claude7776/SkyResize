"""
test_main.py
=============

Tests unitaires du module `src.main` : point d'entrée principal, logique
de dispatch CLI vs GUI.
"""

from __future__ import annotations

import sys

import pytest

from src.main import _should_launch_gui, main


class TestShouldLaunchGui:
    def test_no_args_returns_true(self) -> None:
        assert _should_launch_gui([]) is True

    def test_gui_flag_returns_true(self) -> None:
        assert _should_launch_gui(["--gui"]) is True

    def test_gui_flag_among_other_args_returns_true(self) -> None:
        # "--gui" mélangé à des flags globaux (pas une sous-commande CLI)
        # doit tout de même lancer la GUI.
        assert _should_launch_gui(["--verbose", "--gui"]) is True

    def test_gui_flag_with_command_returns_false(self) -> None:
        # Un "--gui" mélangé à une vraie sous-commande CLI doit déléguer
        # au CLI (voir test_cli_command_with_gui_flag_filters_out_gui).
        assert _should_launch_gui(["--gui", "version"]) is False

    def test_cli_command_returns_false(self) -> None:
        assert _should_launch_gui(["resize", "--help"]) is False

    def test_version_command_returns_false(self) -> None:
        assert _should_launch_gui(["version"]) is False

    def test_doctor_command_returns_false(self) -> None:
        assert _should_launch_gui(["doctor"]) is False


class TestMainCliDispatch:
    def test_version_command_returns_zero(self) -> None:
        result = main(["version"])
        assert result == 0

    def test_doctor_command_returns_zero(self) -> None:
        result = main(["doctor"])
        assert result == 0

    def test_no_command_returns_zero(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # Sans argument, main() lance la GUI : on la simule pour ne pas
        # ouvrir une vraie fenêtre / boucle d'événements pendant les tests.
        monkeypatch.setattr("src.gui.launch_gui", lambda: 0)
        result = main([])
        assert result == 0

    def test_version_output_contains_app_name(self, capsys: pytest.CaptureFixture) -> None:
        main(["version"])
        captured = capsys.readouterr()
        assert "SkyResize" in captured.out

    def test_doctor_output_contains_python_version(self, capsys: pytest.CaptureFixture) -> None:
        main(["doctor"])
        captured = capsys.readouterr()
        assert "Python" in captured.out or "Diagnostic" in captured.out

    def test_help_contains_usage(self, capsys: pytest.CaptureFixture) -> None:
        # `src.main.main([])` lance la GUI (voir test_no_command_returns_zero) ;
        # le texte d'usage n'est affiché que par le CLI lui-même lorsqu'il est
        # invoqué sans sous-commande, donc on teste `src.cli.main` directement.
        from src.cli import main as cli_main

        result = cli_main([])
        captured = capsys.readouterr()
        assert result == 0
        assert "usage" in captured.out.lower() or "SkyResize" in captured.out


class TestMainGuiDispatch:
    def test_gui_flag_attempts_import(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """--gui seul doit tenter d'importer et lancer launch_gui."""
        called = False

        def fake_launch_gui() -> int:
            nonlocal called
            called = True
            return 0

        monkeypatch.setattr("src.gui.launch_gui", fake_launch_gui)
        result = main(["--gui"])
        assert called is True
        assert result == 0

    def test_gui_import_error_returns_one(self, monkeypatch: pytest.MonkeyPatch) -> None:
        def failing_import() -> int:
            raise ImportError("PySide6 manquant")

        monkeypatch.setattr("src.gui.launch_gui", failing_import)
        # On simule le cas où l'import échoue en patchant _should_launch_gui
        # pour forcer le chemin GUI, et on monkeypatch l'import dans main
        import builtins

        original_import = builtins.__import__

        def mock_import(name, *args, **kwargs):
            if name == "src.gui":
                raise ImportError("PySide6 manquant")
            return original_import(name, *args, **kwargs)

        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(builtins, "__import__", mock_import)
            result = main(["--gui"])
            assert result == 1

    def test_cli_command_with_gui_flag_filters_out_gui(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Combiner --gui avec une commande CLI doit filtrer --gui et exécuter le CLI."""
        import src.cli as cli_module

        original_cli_main = cli_module.main
        received_args: list[str] | None = None

        def fake_cli_main(argv: list[str] | None = None) -> int:
            nonlocal received_args
            received_args = argv
            return 0

        monkeypatch.setattr(cli_module, "main", fake_cli_main)

        result = main(["--gui", "version"])

        assert result == 0
        assert received_args is not None
        assert "--gui" not in received_args
        assert "version" in received_args

