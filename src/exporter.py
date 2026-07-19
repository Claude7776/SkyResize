"""
exporter.py
===========

Gestion de l'export des fichiers traités par SkyResize vers le répertoire
`exports/` (ou tout autre répertoire choisi par l'utilisateur).

Ce module s'occupe de copier/déplacer les fichiers générés, d'éviter les
collisions de noms, et de produire un petit rapport d'export exploitable
par le CLI ou la GUI.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from src.constants import EXPORTS_DIR
from src.logger import get_logger
from src.utils import ensure_directory, format_bytes, generate_unique_filename
from src.validators import validate_output_directory

logger = get_logger(__name__)


# ==============================================================================
# Exceptions
# ==============================================================================

class ExportError(Exception):
    """Exception levée lorsqu'une opération d'export échoue."""


# ==============================================================================
# Structures de résultat
# ==============================================================================

@dataclass
class ExportedFile:
    """
    Représente un fichier ayant été exporté.

    Attributes:
        source_path: Chemin d'origine du fichier.
        destination_path: Chemin final du fichier exporté.
        size_bytes: Taille du fichier exporté, en octets.
    """

    source_path: Path
    destination_path: Path
    size_bytes: int


@dataclass
class ExportReport:
    """
    Rapport récapitulatif d'une opération d'export (potentiellement
    multi-fichiers).

    Attributes:
        exported_files: Liste des fichiers exportés avec succès.
        destination_dir: Répertoire de destination utilisé.
        timestamp: Horodatage de l'export.
    """

    exported_files: list[ExportedFile] = field(default_factory=list)
    destination_dir: Path = EXPORTS_DIR
    timestamp: datetime = field(default_factory=datetime.now)

    @property
    def total_size_bytes(self) -> int:
        """Taille cumulée de tous les fichiers exportés, en octets."""
        return sum(f.size_bytes for f in self.exported_files)

    @property
    def file_count(self) -> int:
        """Nombre de fichiers exportés."""
        return len(self.exported_files)

    def summary(self) -> str:
        """
        Génère un résumé lisible du rapport d'export.

        Returns:
            str: résumé formaté, prêt à être affiché en CLI.
        """
        lines = [
            f"Export terminé : {self.file_count} fichier(s) "
            f"({format_bytes(self.total_size_bytes)}) vers {self.destination_dir}",
        ]
        for exported in self.exported_files:
            lines.append(
                f"  - {exported.destination_path.name} "
                f"({format_bytes(exported.size_bytes)})"
            )
        return "\n".join(lines)


# ==============================================================================
# Service d'export
# ==============================================================================

class ExportManager:
    """
    Gère l'export de fichiers générés par SkyResize vers un répertoire de
    destination (par défaut : `exports/`).
    """

    def __init__(self, destination_dir: Path = EXPORTS_DIR) -> None:
        """
        Args:
            destination_dir: Répertoire de destination des exports.
        """
        self.destination_dir = destination_dir

    def export_file(
        self,
        source_path: Path,
        new_name: str | None = None,
        overwrite: bool = False,
    ) -> ExportedFile:
        """
        Exporte (copie) un fichier vers le répertoire de destination.

        Args:
            source_path: Fichier source à exporter.
            new_name: Nom de fichier souhaité pour la destination. Si non
                fourni, le nom d'origine est conservé (avec suffixe unique
                en cas de collision, sauf si `overwrite=True`).
            overwrite: Si True, écrase un fichier de destination existant
                portant le même nom plutôt que de générer un nom unique.

        Returns:
            ExportedFile: informations sur le fichier exporté.

        Raises:
            ExportError: si le fichier source n'existe pas ou si la copie
                échoue.
        """
        if not source_path.exists():
            raise ExportError(f"Le fichier source n'existe pas : {source_path}")

        validate_output_directory(self.destination_dir).raise_if_invalid()
        ensure_directory(self.destination_dir)

        target_name = new_name or source_path.name
        destination_path = self.destination_dir / target_name

        if destination_path.exists() and not overwrite:
            destination_path = self.destination_dir / generate_unique_filename(
                Path(target_name).stem, Path(target_name).suffix
            )

        try:
            shutil.copy2(source_path, destination_path)
        except OSError as exc:
            raise ExportError(
                f"Impossible d'exporter {source_path.name} : {exc}"
            ) from exc

        size_bytes = destination_path.stat().st_size
        logger.info(f"Fichier exporté : {destination_path} ({format_bytes(size_bytes)})")

        return ExportedFile(
            source_path=source_path,
            destination_path=destination_path,
            size_bytes=size_bytes,
        )

    def export_many(
        self,
        source_paths: list[Path],
        overwrite: bool = False,
    ) -> ExportReport:
        """
        Exporte plusieurs fichiers en une seule opération et retourne un
        rapport consolidé.

        Args:
            source_paths: Liste des fichiers source à exporter.
            overwrite: Si True, écrase les fichiers de destination existants.

        Returns:
            ExportReport: rapport consolidé de l'export.
        """
        report = ExportReport(destination_dir=self.destination_dir)

        for source_path in source_paths:
            try:
                exported = self.export_file(source_path, overwrite=overwrite)
                report.exported_files.append(exported)
            except ExportError as exc:
                logger.error(str(exc))

        return report
