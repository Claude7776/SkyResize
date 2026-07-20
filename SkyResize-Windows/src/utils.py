"""
utils.py — Fonctions utilitaires génériques sans dépendance métier.

Rassemble les helpers réutilisables : formatage, fichiers, timing, etc.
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


# ==============================================================================
# Formatage
# ==============================================================================

def format_bytes(size_bytes: int | float, decimals: int = 2) -> str:
    """
    Convertit une taille en octets en chaîne lisible (Ko, Mo, Go).

    Args:
        size_bytes: Taille en octets.
        decimals: Nombre de décimales.

    Returns:
        str: ex. "2.35 Mo".
    """
    units = ("o", "Ko", "Mo", "Go", "To")
    size = float(size_bytes)

    for unit in units:
        if size < 1024.0 or unit == units[-1]:
            return f"{size:.{decimals}f} {unit}"
        size /= 1024.0

    return f"{size_bytes} o"


def format_duration(seconds: float) -> str:
    """
    Formate une durée en secondes en chaîne lisible.

    Args:
        seconds: Durée en secondes.

    Returns:
        str: ex. "2m 34s" ou "1.2s".
    """
    if seconds < 1:
        return f"{seconds * 1000:.0f}ms"
    if seconds < 60:
        return f"{seconds:.1f}s"
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes}m {secs}s"


def format_dimensions(width: int, height: int) -> str:
    """Formate des dimensions en pixels : '1920 x 1080 px'."""
    return f"{width} x {height} px"


# ==============================================================================
# Fichiers
# ==============================================================================

def ensure_directory(directory: Path) -> Path:
    """Crée un répertoire (et parents) s'il n'existe pas."""
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def safe_stem(file_path: Path) -> str:
    """
    Retourne le nom de fichier sans extension, nettoyé des caractères
    problématiques.

    Args:
        file_path: Chemin du fichier source.

    Returns:
        str: Nom de base nettoyé (ex: "mon_image_123").
    """
    stem = file_path.stem
    cleaned = "".join(c if c.isalnum() or c in ("-", "_", " ") else "_" for c in stem)
    return cleaned.strip() or "output"


def generate_unique_filename(base_name: str, extension: str) -> str:
    """
    Génère un nom de fichier unique avec un court UUID.

    Args:
        base_name: Nom de base (sans extension).
        extension: Extension (avec ou sans '.').

    Returns:
        str: ex. "cover_a1b2c3d4.png".
    """
    ext = extension if extension.startswith(".") else f".{extension}"
    short_uuid = uuid.uuid4().hex[:8]
    return f"{base_name}_{short_uuid}{ext}"


def get_file_hash(file_path: Path, algorithm: str = "sha256") -> str:
    """Calcule l'empreinte (hash) d'un fichier."""
    hasher = hashlib.new(algorithm)
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


# ==============================================================================
# Validation basique
# ==============================================================================

def is_supported_extension(file_path: Path, extensions: tuple[str, ...]) -> bool:
    """Vérifie si l'extension du fichier est dans la liste supportée."""
    return file_path.suffix.lower() in extensions


# ==============================================================================
# Contexte / Timing
# ==============================================================================

@contextmanager
def timer(label: str = "Opération") -> Iterator[None]:
    """
    Gestionnaire de contexte mesurant et journalisant la durée d'exécution.

    Args:
        label: Libellé de l'opération.
    """
    start = time.perf_counter()
    try:
        yield
    finally:
        elapsed = time.perf_counter() - start
        logger.debug(f"{label} terminé en {elapsed:.3f}s")


# ==============================================================================
# Math
# ==============================================================================

def clamp(value: int | float, minimum: int | float, maximum: int | float) -> int | float:
    """Contraint une valeur entre min et max."""
    return max(minimum, min(value, maximum))


def round_half_up(value: float, decimals: int = 2) -> float:
    """Arrondi classique (0.5 vers le haut)."""
    factor = 10 ** decimals
    return int(value * factor + 0.5) / factor

