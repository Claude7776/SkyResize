"""
cli.py
======

Interface en ligne de commande (CLI) de SkyResize, construite avec
`argparse`.

Commandes disponibles :
    skyresize resize     - Redimensionne une image ou un PDF au format KDP
    skyresize info        - Affiche les informations d'un fichier
    skyresize calculate   - Calcule les dimensions KDP (dos, couverture...)
    skyresize validate    - Valide qu'un fichier respecte les contraintes KDP
    skyresize export      - Exporte un fichier vers le dossier exports/
    skyresize version     - Affiche la version de SkyResize
    skyresize doctor      - Diagnostique l'environnement d'exécution
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from src.calculator import CalculationError, KDPCalculator
from src.constants import (
    APP_DESCRIPTION,
    APP_NAME,
    DEFAULT_DPI,
    DEFAULT_TRIM_SIZE_KEY,
    KDP_TRIM_SIZES,
    PaperType,
)
from src.converter import ConversionError, FileConverter
from src.exporter import ExportError, ExportManager
from src.imagemagick import ImageMagickNotFoundError, ImageMagickWrapper
from src.logger import get_logger, set_log_level
from src.validators import ValidationError, validate_input_file
from src.version import get_version_string

logger = get_logger(__name__)


# ==============================================================================
# Construction du parseur d'arguments
# ==============================================================================

def build_parser() -> argparse.ArgumentParser:
    """
    Construit l'arborescence complète des commandes et arguments CLI.

    Returns:
        argparse.ArgumentParser: parseur configuré, prêt à l'emploi.
    """
    parser = argparse.ArgumentParser(
        prog="skyresize",
        description=f"{APP_NAME} - {APP_DESCRIPTION}",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Active les logs détaillés (niveau DEBUG).",
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="Lance l'interface graphique au lieu du CLI.",
    )

    subparsers = parser.add_subparsers(dest="command")

    _add_resize_parser(subparsers)
    _add_info_parser(subparsers)
    _add_calculate_parser(subparsers)
    _add_validate_parser(subparsers)
    _add_export_parser(subparsers)
    _add_version_parser(subparsers)
    _add_doctor_parser(subparsers)

    return parser


def _add_resize_parser(subparsers: argparse._SubParsersAction) -> None:
    """Ajoute la sous-commande `resize`."""
    parser = subparsers.add_parser(
        "resize", help="Redimensionne une image ou un PDF au format KDP demandé."
    )
    parser.add_argument("--input", "-i", required=True, type=Path, help="Fichier source.")
    parser.add_argument("--output", "-o", required=True, type=Path, help="Fichier de destination.")
    parser.add_argument(
        "--trim", "-t", default=DEFAULT_TRIM_SIZE_KEY, choices=sorted(KDP_TRIM_SIZES.keys()),
        help=f"Format de trim KDP (défaut : {DEFAULT_TRIM_SIZE_KEY}).",
    )
    parser.add_argument(
        "--mode", choices=("interior", "cover"), default="interior",
        help="Type de redimensionnement : page intérieure ou couverture complète.",
    )
    parser.add_argument("--pages", type=int, default=24, help="Nombre de pages (requis pour --mode cover).")
    parser.add_argument(
        "--paper", default=PaperType.WHITE,
        choices=(PaperType.WHITE, PaperType.CREAM, PaperType.COLOR, PaperType.COLOR_PREMIUM),
        help="Type de papier (requis pour --mode cover).",
    )
    parser.add_argument("--bleed", action="store_true", help="Applique le fond perdu (bleed).")
    parser.add_argument("--dpi", type=int, default=DEFAULT_DPI, help=f"Résolution cible (défaut : {DEFAULT_DPI}).")
    parser.set_defaults(func=_cmd_resize)


def _add_info_parser(subparsers: argparse._SubParsersAction) -> None:
    """Ajoute la sous-commande `info`."""
    parser = subparsers.add_parser("info", help="Affiche les informations d'un fichier.")
    parser.add_argument("--input", "-i", required=True, type=Path, help="Fichier à inspecter.")
    parser.set_defaults(func=_cmd_info)


def _add_calculate_parser(subparsers: argparse._SubParsersAction) -> None:
    """Ajoute la sous-commande `calculate`."""
    parser = subparsers.add_parser("calculate", help="Calcule les dimensions KDP (couverture, dos, intérieur).")
    parser.add_argument(
        "--trim", "-t", default=DEFAULT_TRIM_SIZE_KEY, choices=sorted(KDP_TRIM_SIZES.keys()),
        help=f"Format de trim KDP (défaut : {DEFAULT_TRIM_SIZE_KEY}).",
    )
    parser.add_argument("--pages", type=int, default=24, help="Nombre de pages du livre.")
    parser.add_argument(
        "--paper", default=PaperType.WHITE,
        choices=(PaperType.WHITE, PaperType.CREAM, PaperType.COLOR, PaperType.COLOR_PREMIUM),
        help="Type de papier utilisé.",
    )
    parser.add_argument("--dpi", type=int, default=DEFAULT_DPI, help=f"Résolution cible (défaut : {DEFAULT_DPI}).")
    parser.set_defaults(func=_cmd_calculate)


def _add_validate_parser(subparsers: argparse._SubParsersAction) -> None:
    """Ajoute la sous-commande `validate`."""
    parser = subparsers.add_parser("validate", help="Valide qu'un fichier respecte les contraintes KDP.")
    parser.add_argument("--input", "-i", required=True, type=Path, help="Fichier à valider.")
    parser.set_defaults(func=_cmd_validate)


def _add_export_parser(subparsers: argparse._SubParsersAction) -> None:
    """Ajoute la sous-commande `export`."""
    parser = subparsers.add_parser("export", help="Exporte un ou plusieurs fichiers vers exports/.")
    parser.add_argument("--input", "-i", required=True, nargs="+", type=Path, help="Fichier(s) à exporter.")
    parser.add_argument("--destination", "-d", type=Path, default=None, help="Répertoire de destination (défaut : exports/).")
    parser.add_argument("--overwrite", action="store_true", help="Écrase les fichiers existants de même nom.")
    parser.set_defaults(func=_cmd_export)


def _add_version_parser(subparsers: argparse._SubParsersAction) -> None:
    """Ajoute la sous-commande `version`."""
    parser = subparsers.add_parser("version", help="Affiche la version de SkyResize.")
    parser.set_defaults(func=_cmd_version)


def _add_doctor_parser(subparsers: argparse._SubParsersAction) -> None:
    """Ajoute la sous-commande `doctor`."""
    parser = subparsers.add_parser("doctor", help="Diagnostique l'environnement d'exécution.")
    parser.set_defaults(func=_cmd_doctor)


# ==============================================================================
# Implémentation des commandes
# ==============================================================================

def _cmd_resize(args: argparse.Namespace) -> int:
    """Exécute la commande `resize`."""
    try:
        converter = FileConverter(dpi=args.dpi)

        if args.mode == "cover":
            result = converter.resize_cover_to_kdp(
                args.input, args.output, args.trim, args.pages, args.paper,
            )
        else:
            result = converter.resize_interior_to_kdp(
                args.input, args.output, args.trim, apply_bleed=args.bleed,
            )

        print(f"✅ Fichier redimensionné : {result.output_path}")
        print(f"   Dimensions : {result.width_px} x {result.height_px} px @ {result.dpi} DPI")
        return 0

    except (ConversionError, ImageMagickNotFoundError) as exc:
        print(f"❌ Erreur : {exc}", file=sys.stderr)
        return 1


def _cmd_info(args: argparse.Namespace) -> int:
    """Exécute la commande `info`."""
    try:
        validation = validate_input_file(args.input)
        validation.raise_if_invalid()

        wrapper = ImageMagickWrapper()
        info = wrapper.get_image_info(args.input)

        print(f"Fichier       : {args.input}")
        print(f"Format        : {info.format}")
        print(f"Dimensions    : {info.width_px} x {info.height_px} px")
        print(f"Résolution    : {info.dpi_x:.0f} x {info.dpi_y:.0f} DPI")
        print(f"Taille        : {args.input.stat().st_size / 1024:.2f} Ko")

        for warning in validation.warnings:
            print(f"⚠️  {warning}")

        return 0

    except (ValidationError, ImageMagickNotFoundError) as exc:
        print(f"❌ Erreur : {exc}", file=sys.stderr)
        return 1


def _cmd_calculate(args: argparse.Namespace) -> int:
    """Exécute la commande `calculate`."""
    try:
        calculator = KDPCalculator(dpi=args.dpi)

        cover = calculator.calculate_cover_dimensions(args.trim, args.pages, args.paper)
        interior = calculator.calculate_interior_dimensions(args.trim)

        print(f"Format de trim         : {cover.trim_size.label}")
        print(f"Nombre de pages        : {args.pages}")
        print(f"Type de papier         : {args.paper}")
        print()
        print("--- Intérieur ---")
        print(f"Dimensions (px)        : {interior.width_px} x {interior.height_px}")
        print()
        print("--- Dos (spine) ---")
        print(f"Épaisseur (pouces)     : {cover.spine.inches:.4f} in")
        print(f"Épaisseur (mm)         : {cover.spine.mm:.2f} mm")
        print(f"Épaisseur (px)         : {cover.spine.pixels} px")
        print()
        print("--- Couverture complète ---")
        print(f"Dimensions (pouces)    : {cover.total_width_in:.3f} x {cover.total_height_in:.3f} in")
        print(f"Dimensions (px)        : {cover.total_width_px} x {cover.total_height_px}")
        print(f"Fond perdu             : {cover.bleed_in} in")

        return 0

    except CalculationError as exc:
        print(f"❌ Erreur : {exc}", file=sys.stderr)
        return 1


def _cmd_validate(args: argparse.Namespace) -> int:
    """Exécute la commande `validate`."""
    result = validate_input_file(args.input)

    if result.is_valid:
        print(f"✅ Fichier valide : {args.input}")
    else:
        print(f"❌ Fichier invalide : {args.input}")
        for error in result.errors:
            print(f"   - {error}")

    for warning in result.warnings:
        print(f"⚠️  {warning}")

    return 0 if result.is_valid else 1


def _cmd_export(args: argparse.Namespace) -> int:
    """Exécute la commande `export`."""
    try:
        destination = args.destination
        manager = ExportManager(destination_dir=destination) if destination else ExportManager()
        report = manager.export_many(args.input, overwrite=args.overwrite)
        print(report.summary())
        return 0 if report.file_count == len(args.input) else 1

    except ExportError as exc:
        print(f"❌ Erreur : {exc}", file=sys.stderr)
        return 1


def _cmd_version(_args: argparse.Namespace) -> int:
    """Exécute la commande `version`."""
    print(f"{APP_NAME} version {get_version_string()}")
    return 0


def _cmd_doctor(_args: argparse.Namespace) -> int:
    """
    Exécute la commande `doctor` : diagnostique l'environnement
    d'exécution (Python, ImageMagick, dépendances critiques).
    """
    print(f"🩺 Diagnostic {APP_NAME}\n")

    print(f"Python              : {sys.version.split()[0]}")

    if ImageMagickWrapper.is_available():
        try:
            wrapper = ImageMagickWrapper()
            print(f"ImageMagick         : ✅ {wrapper.get_version()}")
        except ImageMagickNotFoundError:
            print("ImageMagick         : ❌ non détecté")
    else:
        print("ImageMagick         : ❌ non détecté")

    import shutil as _shutil
    if _shutil.which("gs"):
        print("Ghostscript (PDF)   : ✅ détecté")
    else:
        print("Ghostscript (PDF)   : ❌ manquant (requis pour le traitement des PDF)")

    dependencies = ("PIL", "PySide6", "pypdf")
    for dep in dependencies:
        try:
            __import__(dep)
            print(f"{dep:<20}: ✅ installé")
        except ImportError:
            print(f"{dep:<20}: ❌ manquant")

    print(f"\n{APP_NAME} {get_version_string()} - Diagnostic terminé.")
    return 0


# ==============================================================================
# Point d'entrée CLI
# ==============================================================================

def main(argv: list[str] | None = None) -> int:
    """
    Point d'entrée principal du CLI SkyResize.

    Args:
        argv: Liste d'arguments à parser (utilise sys.argv si None).

    Returns:
        int: code de sortie du programme (0 = succès).
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.verbose:
        set_log_level(logging.DEBUG)

    if not getattr(args, "command", None):
        parser.print_help()
        return 0

    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
