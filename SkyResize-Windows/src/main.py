"""
main.py — Point d'entrée principal de SkyResize-Windows.

Décide du mode de lancement :
    - Aucun argument, ou --gui  -> interface graphique (GUI)
    - Sous-commande CLI         -> ligne de commande
"""

from __future__ import annotations

import sys

from src.logger import get_logger

logger = get_logger(__name__)


def _should_launch_gui(argv: list[str]) -> bool:
    """Détermine si la GUI doit être lancée."""
    if not argv:
        return True
    return "--gui" in argv


def main() -> int:
    """Point d'entrée principal."""
    argv = sys.argv[1:]

    if _should_launch_gui(argv):
        try:
            from src.gui import launch_gui
        except ImportError as exc:
            logger.error(f"Impossible de charger la GUI : {exc}")
            print(
                "❌ L'interface graphique nécessite PySide6.\n"
                "   Installez-le avec : pip install PySide6",
                file=sys.stderr,
            )
            return 1
        return launch_gui()

    from src.cli import main as cli_main

    filtered_argv = [arg for arg in argv if arg != "--gui"]
    return cli_main(filtered_argv)


if __name__ == "__main__":
    sys.exit(main())
