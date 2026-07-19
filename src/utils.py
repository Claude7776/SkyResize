"""
utils.py
========

Fonctions utilitaires génériques, sans dépendance métier, réutilisables
dans l'ensemble du projet (CLI, GUI, tests).
"""

from __future__ import annotations

import hashlib
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from src.logger import get_logger

logger = get_logger(__name__)


def format_bytes(size_bytes: int) -> str:
    """
    Convertit une taille en octets en une chaîne lisible (Ko, Mo, Go...).

    Args:
        size_bytes: Taille en octets.

    Returns:
        str: taille formatée, ex: "2.35 Mo".
    """
    units = ("o", "Ko", "Mo", "Go", "To")
    size = float(size_bytes)

    for unit in units:
        if size < 1024.0 or unit == units[-1]:
            return f"{size:.2f} {unit}"
        size /= 1024.0

    return f"{size_bytes} o"  # pragma: no cover - garde-fou théorique


def ensure_directory(directory: Path) -> Path:
    """
    Crée un répertoire (et ses parents) s'il n'existe pas déjà.

    Args:
        directory: Répertoire à créer.

    Returns:
        Path: le même répertoire, garanti existant.
    """
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def generate_unique_filename(base_name: str, extension: str) -> str:
    """
    Génère un nom de fichier unique en ajoutant un court identifiant.

    Args:
        base_name: Nom de base souhaité (sans extension).
        extension: Extension du fichier (avec ou sans point initial).

    Returns:
        str: nom de fichier unique, ex: "cover_a1b2c3d4.png".
    """
    ext = extension if extension.startswith(".") else f".{extension}"
    short_uuid = uuid.uuid4().hex[:8]
    return f"{base_name}_{short_uuid}{ext}"


def get_file_hash(file_path: Path, algorithm: str = "sha256") -> str:
    """
    Calcule l'empreinte (hash) d'un fichier, utile pour la détection de
    doublons ou la vérification d'intégrité.

    Args:
        file_path: Chemin du fichier à analyser.
        algorithm: Algorithme de hash à utiliser ("sha256", "md5"...).

    Returns:
        str: empreinte hexadécimale du fichier.
    """
    hasher = hashlib.new(algorithm)
    with open(file_path, "rb") as file_handle:
        for chunk in iter(lambda: file_handle.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def safe_stem(file_path: Path) -> str:
    """
    Retourne le nom de fichier sans extension, nettoyé des caractères
    problématiques pour un usage en tant que nom de fichier de sortie.

    Args:
        file_path: Chemin du fichier source.

    Returns:
        str: nom de base nettoyé.
    """
    stem = file_path.stem
    cleaned = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in stem)
    return cleaned or "output"


@contextmanager
def timer(label: str = "Opération") -> Iterator[None]:
    """
    Gestionnaire de contexte mesurant et journalisant la durée d'exécution
    d'un bloc de code.

    Args:
        label: Libellé de l'opération chronométrée.

    Example:
        >>> with timer("Redimensionnement"):
        ...     do_heavy_work()
    """
    start = time.perf_counter()
    try:
        yield
    finally:
        elapsed = time.perf_counter() - start
        logger.debug(f"{label} terminé(e) en {elapsed:.3f} secondes")


def round_half_up(value: float, decimals: int = 2) -> float:
    """
    Arrondit une valeur flottante avec un arrondi "classique" (0.5 vers le
    haut), plus intuitif que l'arrondi bancaire par défaut de Python.

    Args:
        value: Valeur à arrondir.
        decimals: Nombre de décimales souhaité.

    Returns:
        float: valeur arrondie.
    """
    factor = 10 ** decimals
    return int(value * factor + 0.5) / factor
