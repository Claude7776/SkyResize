"""
validators.py
==============

Validation des fichiers d'entrée et des paramètres métier (formats KDP,
nombre de pages, type de papier, résolution, etc.) avant tout traitement.

Ce module ne modifie jamais les fichiers : il se contente de vérifier leur
conformité et de retourner un résultat structuré (`ValidationResult`) ou
de lever une exception `ValidationError` en cas d'anomalie bloquante.

Principe SOLID appliqué : chaque fonction de validation a une seule
responsabilité (Single Responsibility Principle), ce qui permet de les
combiner librement depuis le CLI, la GUI ou les tests.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from PIL import Image, UnidentifiedImageError

from src.constants import (
    KDP_TRIM_SIZES,
    MAX_PAGE_COUNT_BW,
    MAX_PAGE_COUNT_COLOR,
    MIN_ACCEPTABLE_DPI,
    MIN_PAGE_COUNT,
    PAPER_THICKNESS_INCHES,
    SUPPORTED_IMAGE_EXTENSIONS,
    SUPPORTED_INPUT_EXTENSIONS,
    SUPPORTED_PDF_EXTENSION,
)
from src.logger import get_logger

logger = get_logger(__name__)


# ==============================================================================
# Exceptions
# ==============================================================================

class ValidationError(Exception):
    """
    Exception levée lorsqu'un fichier ou un paramètre ne respecte pas les
    contraintes attendues par SkyResize ou par les spécifications KDP.
    """


# ==============================================================================
# Structures de résultat
# ==============================================================================

@dataclass
class ValidationResult:
    """
    Résultat structuré d'une validation.

    Attributes:
        is_valid: True si aucune erreur bloquante n'a été détectée.
        errors: Liste des messages d'erreur bloquants.
        warnings: Liste des messages d'avertissement non bloquants
            (ex: DPI un peu faible mais toléré).
    """

    is_valid: bool = True
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def add_error(self, message: str) -> None:
        """Ajoute une erreur bloquante et invalide le résultat."""
        self.errors.append(message)
        self.is_valid = False

    def add_warning(self, message: str) -> None:
        """Ajoute un avertissement non bloquant."""
        self.warnings.append(message)

    def raise_if_invalid(self) -> None:
        """
        Lève une ValidationError si le résultat est invalide.

        Raises:
            ValidationError: si `is_valid` est False, avec le détail des
                erreurs rencontrées.
        """
        if not self.is_valid:
            details = "; ".join(self.errors)
            raise ValidationError(f"Validation échouée : {details}")


# ==============================================================================
# Validation de fichiers
# ==============================================================================

def validate_file_exists(file_path: Path) -> ValidationResult:
    """
    Vérifie qu'un fichier existe bien sur le disque et qu'il s'agit d'un
    fichier régulier (pas un répertoire).

    Args:
        file_path: Chemin du fichier à vérifier.

    Returns:
        ValidationResult: résultat de la validation.
    """
    result = ValidationResult()

    if not file_path.exists():
        result.add_error(f"Le fichier n'existe pas : {file_path}")
    elif not file_path.is_file():
        result.add_error(f"Le chemin ne correspond pas à un fichier : {file_path}")

    return result


def validate_file_extension(
    file_path: Path,
    allowed_extensions: tuple[str, ...] = SUPPORTED_INPUT_EXTENSIONS,
) -> ValidationResult:
    """
    Vérifie que l'extension du fichier fait partie des extensions
    supportées par SkyResize.

    Args:
        file_path: Chemin du fichier à vérifier.
        allowed_extensions: Tuple des extensions autorisées (avec le point,
            ex: (".png", ".jpg")).

    Returns:
        ValidationResult: résultat de la validation.
    """
    result = ValidationResult()
    extension = file_path.suffix.lower()

    if extension not in allowed_extensions:
        allowed_str = ", ".join(allowed_extensions)
        result.add_error(
            f"Extension non supportée '{extension}' pour {file_path.name}. "
            f"Extensions acceptées : {allowed_str}"
        )

    return result


def validate_file_not_empty(file_path: Path) -> ValidationResult:
    """
    Vérifie que le fichier n'est pas vide (0 octet).

    Args:
        file_path: Chemin du fichier à vérifier.

    Returns:
        ValidationResult: résultat de la validation.
    """
    result = ValidationResult()

    try:
        if file_path.stat().st_size == 0:
            result.add_error(f"Le fichier est vide : {file_path}")
    except OSError as exc:
        result.add_error(f"Impossible de lire les informations du fichier : {exc}")

    return result


def validate_image_file(file_path: Path) -> ValidationResult:
    """
    Valide un fichier image (PNG/JPG) : existence, extension, intégrité,
    dimensions et résolution (DPI).

    Args:
        file_path: Chemin de l'image à valider.

    Returns:
        ValidationResult: résultat combiné de toutes les vérifications.
    """
    result = ValidationResult()

    for sub_result in (
        validate_file_exists(file_path),
        validate_file_extension(file_path, SUPPORTED_IMAGE_EXTENSIONS),
        validate_file_not_empty(file_path),
    ):
        result.errors.extend(sub_result.errors)
        result.warnings.extend(sub_result.warnings)
        if not sub_result.is_valid:
            result.is_valid = False

    # Si des erreurs bloquantes existent déjà, inutile d'ouvrir le fichier.
    if not result.is_valid:
        return result

    try:
        with Image.open(file_path) as image:
            image.verify()  # Vérifie l'intégrité du fichier image

        # Réouverture nécessaire après verify() (qui invalide l'objet Image)
        with Image.open(file_path) as image:
            width_px, height_px = image.size
            dpi_x, dpi_y = image.info.get("dpi", (MIN_ACCEPTABLE_DPI, MIN_ACCEPTABLE_DPI))

            if width_px <= 0 or height_px <= 0:
                result.add_error(f"Dimensions invalides ({width_px}x{height_px}px)")

            if dpi_x < MIN_ACCEPTABLE_DPI or dpi_y < MIN_ACCEPTABLE_DPI:
                result.add_warning(
                    f"Résolution faible détectée ({dpi_x:.0f}x{dpi_y:.0f} DPI). "
                    f"Amazon KDP recommande au moins {MIN_ACCEPTABLE_DPI} DPI."
                )

    except UnidentifiedImageError:
        result.add_error(f"Le fichier n'est pas une image valide : {file_path}")
    except OSError as exc:
        result.add_error(f"Erreur lors de la lecture de l'image : {exc}")

    return result


def validate_pdf_file(file_path: Path) -> ValidationResult:
    """
    Valide un fichier PDF : existence, extension, intégrité et lisibilité
    via pypdf.

    Args:
        file_path: Chemin du fichier PDF à valider.

    Returns:
        ValidationResult: résultat combiné de toutes les vérifications.
    """
    result = ValidationResult()

    for sub_result in (
        validate_file_exists(file_path),
        validate_file_extension(file_path, (SUPPORTED_PDF_EXTENSION,)),
        validate_file_not_empty(file_path),
    ):
        result.errors.extend(sub_result.errors)
        result.warnings.extend(sub_result.warnings)
        if not sub_result.is_valid:
            result.is_valid = False

    if not result.is_valid:
        return result

    try:
        from pypdf import PdfReader

        reader = PdfReader(str(file_path))
        page_count = len(reader.pages)

        if page_count == 0:
            result.add_error("Le PDF ne contient aucune page.")

        if reader.is_encrypted:
            result.add_warning(
                "Le PDF est chiffré/protégé, le traitement pourrait échouer."
            )

    except ImportError:
        result.add_warning(
            "pypdf n'est pas installé : la vérification approfondie du PDF "
            "a été ignorée."
        )
    except Exception as exc:  # pypdf peut lever divers types d'exceptions
        result.add_error(f"Le fichier PDF semble corrompu ou illisible : {exc}")

    return result


def validate_input_file(file_path: Path) -> ValidationResult:
    """
    Point d'entrée générique de validation : détecte automatiquement le
    type de fichier (image ou PDF) et applique la validation appropriée.

    Args:
        file_path: Chemin du fichier à valider.

    Returns:
        ValidationResult: résultat de la validation.
    """
    extension = file_path.suffix.lower()

    if extension == SUPPORTED_PDF_EXTENSION:
        return validate_pdf_file(file_path)
    elif extension in SUPPORTED_IMAGE_EXTENSIONS:
        return validate_image_file(file_path)

    result = ValidationResult()
    result.add_error(
        f"Type de fichier non reconnu '{extension}'. "
        f"Formats supportés : {', '.join(SUPPORTED_INPUT_EXTENSIONS)}"
    )
    return result


# ==============================================================================
# Validation des paramètres métier KDP
# ==============================================================================

def validate_trim_size_key(trim_size_key: str) -> ValidationResult:
    """
    Vérifie que la clé de format de trim fournie correspond à un format
    KDP connu.

    Args:
        trim_size_key: Clé du format (ex: "6x9").

    Returns:
        ValidationResult: résultat de la validation.
    """
    result = ValidationResult()

    if trim_size_key not in KDP_TRIM_SIZES:
        available = ", ".join(sorted(KDP_TRIM_SIZES.keys()))
        result.add_error(
            f"Format de trim inconnu '{trim_size_key}'. "
            f"Formats disponibles : {available}"
        )

    return result


def validate_paper_type(paper_type: str) -> ValidationResult:
    """
    Vérifie que le type de papier fourni est un type de papier KDP valide.

    Args:
        paper_type: Identifiant du type de papier (voir PaperType).

    Returns:
        ValidationResult: résultat de la validation.
    """
    result = ValidationResult()

    if paper_type not in PAPER_THICKNESS_INCHES:
        available = ", ".join(sorted(PAPER_THICKNESS_INCHES.keys()))
        result.add_error(
            f"Type de papier inconnu '{paper_type}'. "
            f"Types disponibles : {available}"
        )

    return result


def validate_page_count(page_count: int, is_color: bool = False) -> ValidationResult:
    """
    Vérifie que le nombre de pages respecte les bornes imposées par
    Amazon KDP (minimum 24 pages, maximum variable selon le mode couleur).

    Args:
        page_count: Nombre de pages du livre.
        is_color: True si l'intérieur du livre est en couleur.

    Returns:
        ValidationResult: résultat de la validation.
    """
    result = ValidationResult()
    max_pages = MAX_PAGE_COUNT_COLOR if is_color else MAX_PAGE_COUNT_BW

    if page_count < MIN_PAGE_COUNT:
        result.add_error(
            f"Le nombre de pages ({page_count}) est inférieur au minimum "
            f"KDP requis ({MIN_PAGE_COUNT})."
        )
    elif page_count > max_pages:
        result.add_error(
            f"Le nombre de pages ({page_count}) dépasse le maximum KDP "
            f"autorisé ({max_pages}) pour ce mode {'couleur' if is_color else 'noir & blanc'}."
        )

    return result


def validate_output_directory(directory: Path) -> ValidationResult:
    """
    Vérifie qu'un répertoire de sortie existe (ou peut être créé) et qu'il
    est accessible en écriture.

    Args:
        directory: Répertoire de sortie cible.

    Returns:
        ValidationResult: résultat de la validation.
    """
    result = ValidationResult()

    try:
        directory.mkdir(parents=True, exist_ok=True)
        test_file = directory / ".skyresize_write_test"
        test_file.touch()
        test_file.unlink()
    except OSError as exc:
        result.add_error(
            f"Le répertoire de sortie n'est pas accessible en écriture "
            f"({directory}) : {exc}"
        )

    return result
