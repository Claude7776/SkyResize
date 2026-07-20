"""
updater.py — Système de mise à jour automatique pour SkyResize-Windows.

Vérifie périodiquement si une nouvelle version est disponible en
comparant la version locale avec un fichier version.json distant.

Fonctionnalités :
    - Vérification asynchrone des mises à jour
    - Téléchargement du nouvel installateur
    - Possibilité d'ignorer une version spécifique
    - Journalisation des vérifications
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable, Optional

from src.config import APP_NAME, APP_VERSION, UPDATE_DIR, VERSION_JSON
from src.logger import get_logger
from src.version import get_version_info, VersionInfo

logger = get_logger(__name__)


# ==============================================================================
# Constantes
# ==============================================================================

_CHECK_INTERVAL_HOURS: int = 24

_DEFAULT_VERSION_URL: str = (
    "https://raw.githubusercontent.com/votre-org/SkyResize-Windows/main/update/version.json"
)

_DOWNLOAD_TIMEOUT: int = 300


# ==============================================================================
# Structures de données
# ==============================================================================

@dataclass(frozen=True)
class UpdateInfo:
    """
    Informations sur une mise à jour disponible.

    Attributes:
        version: Version disponible.
        release_date: Date de publication (YYYY-MM-DD).
        download_url: URL de téléchargement de l'installateur.
        checksum: SHA256 du fichier téléchargeable (optionnel).
        changelog: Liste des changements de cette version.
        is_newer: True si cette version est plus récente que la locale.
    """

    version: VersionInfo
    release_date: str
    download_url: str
    checksum: str = ""
    changelog: list[str] = field(default_factory=list)
    is_newer: bool = True

    @property
    def version_str(self) -> str:
        """Version sous forme de chaîne courte."""
        return str(self.version)


@dataclass
class UpdateCheckResult:
    """
    Résultat d'une vérification de mise à jour.

    Attributes:
        update_available: True si une mise à jour est disponible.
        current_version: Version actuelle de l'application.
        update_info: Détails de la mise à jour (None si aucune).
        error: Message d'erreur si la vérification a échoué.
        checked_at: Horodatage de la vérification.
    """

    update_available: bool = False
    current_version: str = APP_VERSION
    update_info: Optional[UpdateInfo] = None
    error: Optional[str] = None
    checked_at: datetime = field(default_factory=datetime.now)


# ==============================================================================
# Comparateur de versions SemVer
# ==============================================================================

def _parse_version(version_str: str) -> Optional[VersionInfo]:
    """
    Parse une chaîne de version SemVer en VersionInfo.

    Args:
        version_str: Chaîne de version (ex: "2.0.1" ou "2.0.0-beta").

    Returns:
        VersionInfo ou None si le format est invalide.
    """
    try:
        parts = version_str.strip().split("-", 1)
        numbers = parts[0].split(".")

        if len(numbers) != 3:
            return None

        major, minor, patch = int(numbers[0]), int(numbers[1]), int(numbers[2])
        pre_release = parts[1] if len(parts) > 1 else ""

        return VersionInfo(
            major=major,
            minor=minor,
            patch=patch,
            pre_release=pre_release,
        )
    except (ValueError, IndexError):
        return None


def _is_newer_version(local: VersionInfo, remote: VersionInfo) -> bool:
    """
    Compare deux versions SemVer.

    Args:
        local: Version locale actuelle.
        remote: Version distante à comparer.

    Returns:
        bool: True si remote > local.
    """
    if remote.major > local.major:
        return True
    if remote.major < local.major:
        return False

    if remote.minor > local.minor:
        return True
    if remote.minor < local.minor:
        return False

    if remote.patch > local.patch:
        return True
    if remote.patch < local.patch:
        return False

    # Mêmes chiffres : la version stable est plus récente que la pré-release
    if local.pre_release and not remote.pre_release:
        return True
    if not local.pre_release and remote.pre_release:
        return False

    return False


# ==============================================================================
# Gestionnaire de mises à jour
# ==============================================================================

class UpdateManager:
    """
    Gère la vérification, le téléchargement et l'installation des mises
    à jour de SkyResize-Windows.
    """

    def __init__(
        self,
        current_version: str = APP_VERSION,
        version_url: str = _DEFAULT_VERSION_URL,
        local_version_json: Optional[Path] = None,
    ) -> None:
        """
        Args:
            current_version: Version actuelle de l'application.
            version_url: URL du fichier version.json distant.
            local_version_json: Chemin vers le version.json local.
        """
        self.current_version_str = current_version
        self.current_version = get_version_info()
        self.version_url = version_url
        self.local_version_json = local_version_json or VERSION_JSON
        self._last_check: Optional[datetime] = None
        self._last_result: Optional[UpdateCheckResult] = None
        self._download_progress: float = 0.0
        self._on_progress: Optional[Callable[[float], None]] = None

    # ------------------------------------------------------------------
    # Vérification des mises à jour
    # ------------------------------------------------------------------

    def check_for_updates(
        self,
        force: bool = False,
        timeout: int = 10,
    ) -> UpdateCheckResult:
        """
        Vérifie si une mise à jour est disponible.

        Args:
            force: Si True, force une nouvelle vérification.
            timeout: Délai maximum pour la requête HTTP.

        Returns:
            UpdateCheckResult: résultat de la vérification.
        """
        if not force and self._last_result is not None and self._last_check is not None:
            elapsed = datetime.now() - self._last_check
            if elapsed < timedelta(hours=_CHECK_INTERVAL_HOURS):
                logger.debug(
                    f"Dernière vérification il y a {elapsed.total_seconds():.0f}s. Cache utilisé."
                )
                return self._last_result

        self._last_check = datetime.now()

        try:
            remote_data = self._fetch_remote_version_json(timeout)

            if remote_data is None:
                logger.debug("Lecture du version.json local (fallback)")
                remote_data = self._read_local_version_json()

            if remote_data is None:
                result = UpdateCheckResult(
                    update_available=False,
                    error="Impossible de récupérer les informations de version.",
                    checked_at=self._last_check,
                )
                self._last_result = result
                return result

            remote_version = _parse_version(remote_data.get("version", ""))
            if remote_version is None:
                result = UpdateCheckResult(
                    update_available=False,
                    error=f"Format de version invalide : '{remote_data.get('version')}'",
                    checked_at=self._last_check,
                )
                self._last_result = result
                return result

            is_newer = _is_newer_version(self.current_version, remote_version)

            update_info = UpdateInfo(
                version=remote_version,
                release_date=remote_data.get("release_date", ""),
                download_url=remote_data.get("download_url", ""),
                checksum=remote_data.get("checksum", ""),
                changelog=remote_data.get("changelog", []),
                is_newer=is_newer,
            )

            result = UpdateCheckResult(
                update_available=is_newer,
                current_version=self.current_version_str,
                update_info=update_info,
                checked_at=self._last_check,
            )

            self._last_result = result

            if is_newer:
                logger.info(
                    f"Mise à jour disponible : {remote_version} "
                    f"(actuelle : {self.current_version_str})"
                )
            else:
                logger.debug(f"Version à jour : {self.current_version_str}")

            return result

        except Exception as exc:
            logger.error(f"Échec de la vérification des mises à jour : {exc}")
            result = UpdateCheckResult(
                update_available=False,
                error=str(exc),
                checked_at=self._last_check or datetime.now(),
            )
            self._last_result = result
            return result

    def _fetch_remote_version_json(self, timeout: int) -> Optional[dict]:
        """
        Récupère le fichier version.json distant via HTTP.

        Args:
            timeout: Délai maximum pour la requête.

        Returns:
            dict ou None si échec.
        """
        try:
            import urllib.request
            import urllib.error

            req = urllib.request.Request(
                self.version_url,
                headers={"User-Agent": f"{APP_NAME}/{self.current_version_str}"},
            )

            with urllib.request.urlopen(req, timeout=timeout) as response:
                if response.status == 200:
                    return json.loads(response.read().decode("utf-8"))

            return None

        except (urllib.error.URLError, urllib.error.HTTPError, OSError, json.JSONDecodeError) as exc:
            logger.debug(f"Impossible de contacter le serveur distant : {exc}")
            return None

    def _read_local_version_json(self) -> Optional[dict]:
        """
        Lit le fichier version.json local.

        Returns:
            dict ou None si le fichier n'existe pas ou est invalide.
        """
        try:
            if self.local_version_json.exists():
                with open(self.local_version_json, "r", encoding="utf-8") as f:
                    return json.load(f)
        except (OSError, json.JSONDecodeError) as exc:
            logger.debug(f"Impossible de lire le fichier local : {exc}")
        return None

    # ------------------------------------------------------------------
    # Téléchargement
    # ------------------------------------------------------------------

    def download_update(
        self,
        update_info: UpdateInfo,
        download_dir: Optional[Path] = None,
        on_progress: Optional[Callable[[float], None]] = None,
    ) -> Optional[Path]:
        """
        Télécharge l'installateur de la mise à jour.

        Args:
            update_info: Informations de la mise à jour.
            download_dir: Répertoire de destination (temp par défaut).
            on_progress: Callback de progression (0.0 à 1.0).

        Returns:
            Path du fichier téléchargé, ou None si échec.
        """
        if not update_info.download_url:
            logger.error("Aucune URL de téléchargement.")
            return None

        target_dir = download_dir or Path(tempfile.gettempdir()) / f"{APP_NAME}_update"
        target_dir.mkdir(parents=True, exist_ok=True)

        filename = update_info.download_url.rstrip("/").split("/")[-1] or f"{APP_NAME}-{update_info.version_str}-Setup.exe"
        target_path = target_dir / filename

        self._on_progress = on_progress

        try:
            import urllib.request

            logger.info(f"Téléchargement : {update_info.download_url} -> {target_path}")

            def _report_progress(block_count: int, block_size: int, total_size: int) -> None:
                if total_size > 0 and on_progress:
                    progress = min(1.0, (block_count * block_size) / total_size)
                    on_progress(progress)
                    self._download_progress = progress

            urllib.request.urlretrieve(
                update_info.download_url,
                str(target_path),
                reporthook=_report_progress if on_progress else None,
            )

            if update_info.checksum:
                if not self._verify_checksum(target_path, update_info.checksum):
                    logger.error("La somme de contrôle ne correspond pas.")
                    target_path.unlink(missing_ok=True)
                    return None

            logger.info(f"Téléchargement terminé : {target_path}")
            self._download_progress = 1.0
            return target_path

        except Exception as exc:
            logger.error(f"Échec du téléchargement : {exc}")
            return None

    @staticmethod
    def _verify_checksum(file_path: Path, expected_checksum: str) -> bool:
        """
        Vérifie la somme SHA256 d'un fichier téléchargé.

        Args:
            file_path: Chemin du fichier.
            expected_checksum: SHA256 attendu.

        Returns:
            bool: True si la somme correspond.
        """
        if not expected_checksum:
            return True

        import hashlib
        hasher = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(65536), b""):
                    hasher.update(chunk)
            return hasher.hexdigest().lower() == expected_checksum.lower()
        except OSError:
            return False

    # ------------------------------------------------------------------
    # Installation
    # ------------------------------------------------------------------

    def install_update(
        self,
        installer_path: Path,
        silent: bool = True,
    ) -> bool:
        """
        Lance l'installateur de la mise à jour.

        Args:
            installer_path: Chemin vers l'installateur téléchargé.
            silent: Si True, installation silencieuse.

        Returns:
            bool: True si l'installation a été lancée.
        """
        if not installer_path.exists():
            logger.error(f"Installateur introuvable : {installer_path}")
            return False

        try:
            if silent:
                args = [str(installer_path), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"]
            else:
                args = [str(installer_path)]

            logger.info(f"Lancement de l'installateur : {' '.join(args)}")

            subprocess.Popen(
                args,
                shell=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True

        except Exception as exc:
            logger.error(f"Échec du lancement de l'installateur : {exc}")
            return False

    # ------------------------------------------------------------------
    # Gestion des versions ignorées
    # ------------------------------------------------------------------

    def skip_version(self, version_str: str) -> None:
        """
        Marque une version comme ignorée.

        Args:
            version_str: Version à ignorer (ex: "2.1.0").
        """
        try:
            from PySide6.QtCore import QSettings
            settings = QSettings("SkyResize Project", "SkyResize")
            settings.setValue("update/skip_version", version_str)
            settings.sync()
            logger.info(f"Version ignorée : {version_str}")
        except ImportError:
            skip_file = UPDATE_DIR / ".skipped_version"
            try:
                skip_file.parent.mkdir(parents=True, exist_ok=True)
                skip_file.write_text(version_str, encoding="utf-8")
            except OSError as exc:
                logger.warning(f"Impossible d'ignorer la version {version_str} : {exc}")

    def get_skipped_version(self) -> str:
        """
        Récupère la version actuellement ignorée.

        Returns:
            str: Version ignorée (chaîne vide si aucune).
        """
        try:
            from PySide6.QtCore import QSettings
            settings = QSettings("SkyResize Project", "SkyResize")
            version = settings.value("update/skip_version", "")
            return str(version) if version else ""
        except ImportError:
            skip_file = UPDATE_DIR / ".skipped_version"
            if skip_file.exists():
                return skip_file.read_text(encoding="utf-8").strip()
        return ""

    # ------------------------------------------------------------------
    # Propriétés
    # ------------------------------------------------------------------

    @property
    def download_progress(self) -> float:
        """Progression du téléchargement en cours (0.0 à 1.0)."""
        return self._download_progress

    @property
    def last_check_result(self) -> Optional[UpdateCheckResult]:
        """Résultat de la dernière vérification."""
        return self._last_result

    @property
    def can_check(self) -> bool:
        """True si l'intervalle minimum depuis la dernière vérif est écoulé."""
        if self._last_check is None:
            return True
        elapsed = datetime.now() - self._last_check
        return elapsed >= timedelta(hours=_CHECK_INTERVAL_HOURS)


# ==============================================================================
# API de haut niveau
# ==============================================================================

_default_manager: Optional[UpdateManager] = None


def get_update_manager() -> UpdateManager:
    """
    Retourne l'instance unique du gestionnaire de mise à jour.

    Returns:
        UpdateManager: instance singleton.
    """
    global _default_manager
    if _default_manager is None:
        _default_manager = UpdateManager()
    return _default_manager


def check_updates_async(
    callback: Callable[[UpdateCheckResult], None],
    force: bool = False,
) -> threading.Thread:
    """
    Lance une vérification des mises à jour dans un thread séparé.

    Args:
        callback: Fonction appelée avec le résultat.
        force: Si True, force une nouvelle vérification.

    Returns:
        threading.Thread: le thread de vérification (déjà démarré).
    """
    def _check() -> None:
        manager = get_update_manager()
        result = manager.check_for_updates(force=force)
        if callback:
            callback(result)

    thread = threading.Thread(target=_check, daemon=True)
    thread.start()
    return thread


def is_update_available() -> bool:
    """
    Vérification rapide synchrone.

    Returns:
        bool: True si une mise à jour est disponible.
    """
    manager = get_update_manager()
    result = manager.check_for_updates()
    return result.update_available

