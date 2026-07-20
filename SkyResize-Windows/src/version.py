"""
version.py — Point unique de vérité pour la version de SkyResize-Windows.
Version sémantique (SemVer) : MAJOR.MINOR.PATCH[-PRE_RELEASE]
Isolé de toute dépendance pour importation précoce sans risque circulaire.
"""

from __future__ import annotations

from dataclasses import dataclass


_MAJOR: int = 2
_MINOR: int = 0
_PATCH: int = 0
_PRE_RELEASE: str = ""

__version__: str = f"{_MAJOR}.{_MINOR}.{_PATCH}"
if _PRE_RELEASE:
    __version__ = f"{__version__}-{_PRE_RELEASE}"


@dataclass(frozen=True)
class VersionInfo:
    """Représentation structurée de la version."""

    major: int
    minor: int
    patch: int
    pre_release: str = ""

    def __str__(self) -> str:
        base = f"{self.major}.{self.minor}.{self.patch}"
        return f"{base}-{self.pre_release}" if self.pre_release else base

    @property
    def is_stable(self) -> bool:
        return not self.pre_release


def get_version_info() -> VersionInfo:
    """Retourne l'objet VersionInfo de la version courante."""
    return VersionInfo(
        major=_MAJOR,
        minor=_MINOR,
        patch=_PATCH,
        pre_release=_PRE_RELEASE,
    )


def get_version_string() -> str:
    """Retourne la version sous forme de chaîne courte."""
    return __version__

