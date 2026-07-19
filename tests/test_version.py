"""
test_version.py
================

Tests unitaires du module `src.version`.
"""

from __future__ import annotations

from src.version import VersionInfo, __version__, get_version_info, get_version_string


class TestVersionString:
    def test_version_follows_semver_format(self) -> None:
        parts = __version__.split(".")
        assert len(parts) >= 3

    def test_get_version_string_matches_dunder(self) -> None:
        assert get_version_string() == __version__


class TestVersionInfo:
    def test_get_version_info_returns_version_info(self) -> None:
        info = get_version_info()
        assert isinstance(info, VersionInfo)

    def test_str_representation_stable(self) -> None:
        info = VersionInfo(major=2, minor=1, patch=0)
        assert str(info) == "2.1.0"

    def test_str_representation_with_pre_release(self) -> None:
        info = VersionInfo(major=2, minor=1, patch=0, pre_release="beta")
        assert str(info) == "2.1.0-beta"

    def test_is_stable_true_without_pre_release(self) -> None:
        info = VersionInfo(major=1, minor=0, patch=0)
        assert info.is_stable is True

    def test_is_stable_false_with_pre_release(self) -> None:
        info = VersionInfo(major=1, minor=0, patch=0, pre_release="rc1")
        assert info.is_stable is False
