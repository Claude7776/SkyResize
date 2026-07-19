"""
version.py
==========

Point unique de vérité pour la version de SkyResize.

Ce module suit le versionnement sémantique (SemVer) : MAJOR.MINOR.PATCH.
Il est volontairement isolé de toute autre dépendance du projet afin de
pouvoir être importé très tôt (y compris par pyproject.toml / setup si
nécessaire) sans provoquer d'import circulaire.

Exemple d'utilisation :
    >>> from src.version import __version__, get_version_info
    >>> print(__version__)
    '1.0.0'
    >>> get_version_info()
    VersionInfo(major=1, minor=0, patch=0, ...)
"""

from __future__ import annotations

from dataclasses import dataclass


# ==============================================================================
# Version courante de l'application
# ==============================================================================

_MAJOR: int = 1
_MINOR: int = 0
_PATCH: int = 0

# Suffixe optionnel (ex: "beta", "rc1"). Laisser vide pour une version stable.
_PRE_RELEASE: str = ""

__version__: str = f"{_MAJOR}.{_MINOR}.{_PATCH}"
if _PRE_RELEASE:
    __version__ = f"{__version__}-{_PRE_RELEASE}"


@dataclass(frozen=True)
class VersionInfo:
    """
    Représentation structurée de la version de l'application.

    Attributes:
        major: Version majeure (changements incompatibles).
        minor: Version mineure (nouvelles fonctionnalités rétrocompatibles).
        patch: Version de correctif (corrections de bugs).
        pre_release: Suffixe de pré-version (ex: "beta", "rc1"), vide si stable.
    """

    major: int
    minor: int
    patch: int
    pre_release: str = ""

    def __str__(self) -> str:
        """Retourne la représentation textuelle SemVer de la version."""
        base = f"{self.major}.{self.minor}.{self.patch}"
        return f"{base}-{self.pre_release}" if self.pre_release else base

    @property
    def is_stable(self) -> bool:
        """Indique si la version est une version stable (sans pré-release)."""
        return not self.pre_release


def get_version_info() -> VersionInfo:
    """
    Construit et retourne l'objet VersionInfo correspondant à la version
    courante de l'application.

    Returns:
        VersionInfo: informations structurées de version.
    """
    return VersionInfo(
        major=_MAJOR,
        minor=_MINOR,
        patch=_PATCH,
        pre_release=_PRE_RELEASE,
    )


def get_version_string() -> str:
    """
    Retourne la version sous forme de chaîne de caractères (raccourci
    équivalent à __version__, utile pour l'affichage CLI/GUI).

    Returns:
        str: la version au format "MAJOR.MINOR.PATCH[-PRE_RELEASE]".
    """
    return __version__
