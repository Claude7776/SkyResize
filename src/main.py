"""
main.py
=======

Point d'entrée principal de l'application SkyResize.

Ce module décide, en fonction des arguments passés, s'il faut lancer
l'interface graphique (GUI) ou déléguer l'exécution au CLI (`src.cli`).

Règles de démarrage :
    - Aucun argument, ou `--gui`      -> lance l'interface graphique
    - Toute sous-commande CLI connue  -> délègue à `src.cli.main()`

Usage :
    python -m src.main                  # lance la GUI
    python -m src.main --gui            # lance la GUI explicitement
    python -m src.main resize --help    # lance le CLI
"""

from __future__ import annotations

import sys

from src.logger import get_logger

logger = get_logger(__name__)


def _should_launch_gui(argv: list[str]) -> bool:
    """
    Détermine si l'interface graphique doit être lancée en fonction des
    arguments fournis.

    Args:
        argv: Liste des arguments de la ligne de commande (sans le nom du
            programme).

    Returns:
        bool: True si la GUI doit être lancée, False pour déléguer au CLI.
    """
    if not argv:
        return True
    if "--gui" in argv:
        return True
    return False


def main() -> int:
    """
    Point d'entrée principal, appelé au lancement de l'application.

    Returns:
        int: code de sortie du programme.
    """
    argv = sys.argv[1:]

    if _should_launch_gui(argv):
        try:
            from src.gui import launch_gui
        except ImportError as exc:
            logger.error(f"Impossible de charger l'interface graphique : {exc}")
            print(
                "❌ L'interface graphique nécessite PySide6. "
                "Installez-le avec : pip install PySide6",
                file=sys.stderr,
            )
            return 1

        return launch_gui()

    from src.cli import main as cli_main

    # Retire "--gui" de argv s'il est présent aux côtés d'une commande CLI
    # (cas où l'utilisateur combine involontairement les deux modes).
    filtered_argv = [arg for arg in argv if arg != "--gui"]
    return cli_main(filtered_argv)


if __name__ == "__main__":
    sys.exit(main())
