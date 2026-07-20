"""
cli.py — Interface en ligne de commande SkyResize-Windows.

Commandes disponibles :
    skyresize resize     — Redimensionne une image/PDF aux dimensions exactes
    skyresize info       — Affiche les informations d'un fichier
    skyresize convert    — Convertit un fichier d'un format à un autre
    skyresize version    — Affiche la version de SkyResize
    skyresize doctor     — Diagnostique l'environnement d'exécution
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from typing import Optional

from src.config import (
    APP_NAME,
    APP_DESCRIPTION,
    APP_VERSION,
    DEFAULT_DPI,
    SUPPORTED_INPUT_EXTENSIONS,
    SUPPORTED_OUTPUT_EXTENSIONS,
)
from src.converter import (
    ConversionError,
    ConversionResult,
    FileConverter,
    UnsupportedFormatError,
    ValidationError,
)
from src.detector import get_detector, is_imagemagick_available
from src.logger import get_logger, set_log_level
from src.version import get_version_string

logger = get_logger(__name__)


# ==============================================================================
# Construction du parseur
# ==============================================================================

def build_parser() -> argparse.ArgumentParser:
    """
    Construit le parseur d'arguments avec toutes les sous-commandes.

    Returns:
        argparse.ArgumentParser: parseur configuré.
    """
    parser = argparse.ArgumentParser(
        prog="skyresize",
        description=f"{APP_NAME} v{APP_VERSION} — {APP_DESCRIPTION}",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Exemples :\n"
            "  skyresize resize --input image.png --output resized.png --width 1200 --height 1800\n"
            "  skyresize resize --input doc.pdf --output doc_resized.pdf --width 2480 --height 3508 --dpi 300\n"
            "  skyresize info --input image.png\n"
            "  skyresize convert --input image.png --output image.jpg --quality 95\n"
            "  skyresize doctor\n"
            "  skyresize version"
        ),
    )

    # Options globales
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Active les logs détaillés (niveau DEBUG).",
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="Lance l'interface graphique (ignoré en mode CLI).",
    )

    subparsers = parser.add_subparsers(dest="command", help="Commande à exécuter")

    # --- resize ---
    resize_parser = subparsers.add_parser(
        "resize", aliases=["r"],
        help="Redimensionne une image ou un PDF aux dimensions exactes.",
    )
    resize_parser.add_argument("--input", "-i", required=True, type=Path, help="Fichier source.")
    resize_parser.add_argument("--output", "-o", required=True, type=Path, help="Fichier de destination.")
    resize_parser.add_argument("--width", "-w", required=True, type=int, help="Largeur cible en pixels.")
    resize_parser.add_argument("--height", "-ht", required=True, type=int, help="Hauteur cible en pixels.")
    resize_parser.add_argument("--dpi", type=int, default=DEFAULT_DPI, help=f"Résolution cible (défaut : {DEFAULT_DPI}).")
    resize_parser.add_argument("--keep-ratio", action="store_true", help="Préserve les proportions de l'image.")
    resize_parser.set_defaults(func=_cmd_resize)

    # --- info ---
    info_parser = subparsers.add_parser(
        "info", aliases=["i"],
        help="Affiche les informations détaillées d'un fichier.",
    )
    info_parser.add_argument("--input", "-i", required=True, type=Path, help="Fichier à inspecter.")
    info_parser.set_defaults(func=_cmd_info)

    # --- convert ---
    convert_parser = subparsers.add_parser(
        "convert", aliases=["c"],
        help="Convertit un fichier d'un format à un autre (PNG/JPG/PDF).",
    )
    convert_parser.add_argument("--input", "-i", required=True, type=Path, help="Fichier source.")
    convert_parser.add_argument("--output", "-o", required=True, type=Path, help="Fichier de destination (l'extension détermine le format).")
    convert_parser.add_argument("--quality", "-q", type=int, default=92, help="Qualité pour JPG (1-100, défaut : 92).")
    convert_parser.add_argument("--dpi", type=int, default=None, help="Résolution cible (optionnelle).")
    convert_parser.set_defaults(func=_cmd_convert)

    # --- version ---
    version_parser = subparsers.add_parser(
        "version", aliases=["v"],
        help="Affiche la version de SkyResize.",
    )
    version_parser.set_defaults(func=_cmd_version)

    # --- doctor ---
    doctor_parser = subparsers.add_parser(
        "doctor", aliases=["d"],
        help="Diagnostique l'environnement d'exécution.",
    )
    doctor_parser.set_defaults(func=_cmd_doctor)

    return parser


# ==============================================================================
# Implémentation des commandes
# ==============================================================================

def _cmd_resize(args: argparse.Namespace) -> int:
    """
    Exécute la commande `resize` : redimensionne un fichier.

    Args:
        args: Arguments parsés.

    Returns:
        int: code de sortie (0 = succès).
    """
    try:
        converter = FileConverter(dpi=args.dpi)
        result = converter.resize(
            input_path=args.input,
            output_path=args.output,
            width_px=args.width,
            height_px=args.height,
            dpi=args.dpi,
            maintain_aspect_ratio=args.keep_ratio,
        )

        print(f"✅ Redimensionnement réussi :")
        print(f"   Fichier : {result.output_path}")
        print(f"   Dimensions : {result.dimensions_str} @ {result.dpi} DPI")
        print(f"   Taille : {result.output_size_str}")
        return 0

    except (ConversionError, ValidationError, UnsupportedFormatError) as exc:
        print(f"❌ Erreur : {exc}", file=sys.stderr)
        return 1
    except FileNotFoundError as exc:
        print(f"❌ Fichier introuvable : {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        logger.exception("Erreur inattendue lors du redimensionnement")
        print(f"❌ Erreur inattendue : {exc}", file=sys.stderr)
        return 1


def _cmd_info(args: argparse.Namespace) -> int:
    """
    Exécute la commande `info` : affiche les informations d'un fichier.

    Args:
        args: Arguments parsés.

    Returns:
        int: code de sortie (0 = succès).
    """
    try:
        converter = FileConverter()
        info = converter.get_image_info(args.input)

        print(f"📄 {args.input.name}")
        print(f"   Format       : {info.format}")
        print(f"   Dimensions   : {info.width_px} x {info.height_px} px")
        print(f"   Résolution   : {info.dpi_x:.0f} x {info.dpi_y:.0f} DPI")
        print(f"   Mégapixels   : {info.megapixels:.2f} MP")
        print(f"   Taille       : {info.file_size_str}")

        return 0

    except (ValidationError, FileNotFoundError) as exc:
        print(f"❌ Erreur : {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        logger.exception("Erreur lors de la récupération des infos")
        print(f"❌ Erreur : {exc}", file=sys.stderr)
        return 1


def _cmd_convert(args: argparse.Namespace) -> int:
    """
    Exécute la commande `convert` : conversion entre formats.

    Args:
        args: Arguments parsés.

    Returns:
        int: code de sortie (0 = succès).
    """
    try:
        converter = FileConverter()
        result = converter.convert_format(
            input_path=args.input,
            output_path=args.output,
            quality=args.quality,
            dpi=args.dpi,
        )

        print(f"✅ Conversion réussie :")
        print(f"   Source      : {args.input.name} ({result.source_info.format if result.source_info else '?'})")
        print(f"   Destination : {result.output_path.name} ({result.dimensions_str})")
        print(f"   Taille      : {result.output_size_str}")
        return 0

    except (ConversionError, ValidationError, UnsupportedFormatError) as exc:
        print(f"❌ Erreur : {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        logger.exception("Erreur inattendue lors de la conversion")
        print(f"❌ Erreur : {exc}", file=sys.stderr)
        return 1


def _cmd_version(_args: argparse.Namespace) -> int:
    """
    Exécute la commande `version` : affiche la version.

    Args:
        _args: Arguments parsés (non utilisés).

    Returns:
        int: code de sortie (0 = succès).
    """
    print(f"{APP_NAME} version {get_version_string()}")
    return 0


def _cmd_doctor(_args: argparse.Namespace) -> int:
    """
    Exécute la commande `doctor` : diagnostique l'environnement.

    Args:
        _args: Arguments parsés (non utilisés).

    Returns:
        int: code de sortie (0 = succès).
    """
    print(f"🩺 {APP_NAME} — Diagnostic de l'environnement\n")

    # Python
    print(f"🐍 Python           : {sys.version.split()[0]}")

    # ImageMagick
    detector = get_detector()
    if detector.is_available:
        print(f"🖼️  ImageMagick       : ✅ {detector.version or 'détecté'}")
        print(f"   Chemin           : {detector.binary_path}")
    else:
        print(f"🖼️  ImageMagick       : ❌ Non détecté")
        print(f"   Téléchargement   : {detector.download_url}")

    # Ghostscript (optionnel pour PDF)
    import shutil
    gs = shutil.which("gswin64c") or shutil.which("gswin32c") or shutil.which("gs")
    if gs:
        print(f"📄 Ghostscript (PDF) : ✅ Détecté ({gs})")
    else:
        print(f"📄 Ghostscript (PDF) : ⚠️  Non détecté (optionnel)")

    # Dépendances Python
    dependencies = {
        "PySide6": "Interface graphique",
        "PIL": "Traitement d'images",
        "pypdf": "Manipulation PDF",
    }
    print()
    for dep_name, dep_label in dependencies.items():
        try:
            __import__(dep_name)
            import importlib.metadata as _md
            try:
                ver = _md.version(dep_name)
                print(f"   {dep_label:<20}: ✅ {ver}")
            except _md.PackageNotFoundError:
                print(f"   {dep_label:<20}: ✅ installé")
        except ImportError:
            print(f"   {dep_label:<20}: ❌ manquant")

    # Plateforme
    import platform
    print(f"\n💻 Plateforme       : {platform.system()} {platform.release()}")
    print(f"🏗️  Architecture     : {platform.machine()}")

    print(f"\n✅ Diagnostic terminé.")
    return 0


# ==============================================================================
# Point d'entrée CLI
# ==============================================================================

def main(argv: Optional[list[str]] = None) -> int:
    """
    Point d'entrée principal de l'interface CLI.

    Args:
        argv: Arguments à parser (sys.argv[1:] si None).

    Returns:
        int: code de sortie (0 = succès).
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    # Mode verbeux
    if args.verbose:
        set_log_level(logging.DEBUG)

    # Afficher l'aide si aucune commande
    if not getattr(args, "command", None):
        parser.print_help()
        return 0

    # Exécuter la commande
    try:
        return args.func(args)
    except KeyboardInterrupt:
        print("\n⚠️  Opération annulée par l'utilisateur.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())

