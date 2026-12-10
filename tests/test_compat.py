"""Compatibility gate tests (docs/version-matrix.md)."""

from __future__ import annotations

from steadycolor.compat import check_environment, parse_version


def test_parse_version() -> None:
    assert parse_version("21.2.1") == (21, 2, 1)
    assert parse_version("6.12") == (6, 12)
    assert parse_version("нет версии") == ()


def test_supported_environment_has_no_warnings() -> None:
    warnings = check_environment(
        python_version="3.12.16",
        macos_version="27.2.1",
        pyside6_version="6.12.0",
        resolve_version="21.2.1",
    )
    assert warnings == []


def test_old_environment_warns_about_every_axis() -> None:
    warnings = check_environment(
        python_version="3.9.6",
        macos_version="13.0",
        pyside6_version="6.8.0",
        resolve_version="18.6.0",
    )
    assert len(warnings) == 4
    joined = " ".join(warnings)
    assert "Python 3.9.6" in joined
    assert "macOS 13.0" in joined
    assert "PySide6 6.8.0" in joined
    assert "DaVinci Resolve 18.6.0" in joined


def test_future_python_above_pyside_range_warns() -> None:
    warnings = check_environment(
        python_version="3.16.0",
        macos_version="27.2.1",
        pyside6_version="6.12.0",
        resolve_version=None,
    )
    assert any("Python 3.16.0" in warning for warning in warnings)
