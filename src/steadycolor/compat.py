"""Version compatibility gate (docs/version-matrix.md).

The GUI is built only on versions proven on this machine:

* macOS 14.4+ (PySide6/Qt 6.12 floor; owner floor is macOS 15+)
* Python 3.10-3.15 (PySide6 6.12 ``Requires-Python <3.16,>=3.10``)
* PySide6 6.12.x (same line live-tested in gimbal-stability)
* DaVinci Resolve 19.1+ (owner floor; 21.x is what the live protocol proves)

``check_environment`` never raises: it returns human-readable warnings that the
GUI shows in the status bar instead of failing silently.
"""

from __future__ import annotations

import platform
import re
from importlib import metadata
from pathlib import Path
from typing import Final

__all__ = [
    "MAX_PYTHON",
    "MIN_MACOS",
    "MIN_PYTHON",
    "MIN_RESOLVE",
    "REQUIRED_PYSIDE",
    "check_environment",
    "detect_resolve_version",
    "parse_version",
]

MIN_MACOS: Final[tuple[int, int]] = (14, 4)
MIN_PYTHON: Final[tuple[int, int]] = (3, 10)
MAX_PYTHON: Final[tuple[int, int]] = (3, 16)  # exclusive
REQUIRED_PYSIDE: Final[tuple[int, int]] = (6, 12)
MIN_RESOLVE: Final[tuple[int, int]] = (19, 1)

_RESOLVE_PLIST: Final[Path] = Path("/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Info.plist")


def parse_version(text: str) -> tuple[int, ...]:
    """``"21.2.1"`` → ``(21, 2, 1)``; unknown text → ``()``."""
    parts = re.findall(r"\d+", text)
    return tuple(int(p) for p in parts[:3]) if parts else ()


def _at_least(value: tuple[int, ...], floor: tuple[int, ...]) -> bool:
    width = max(len(value), len(floor))
    return value + (0,) * (width - len(value)) >= floor + (0,) * (width - len(floor))


def detect_resolve_version() -> str | None:
    """Installed Resolve version from Info.plist (macOS); ``None`` elsewhere."""
    import plistlib

    try:
        with _RESOLVE_PLIST.open("rb") as fh:
            data = plistlib.load(fh)
    except Exception:  # noqa: BLE001 - missing app / permissions / other OS
        return None
    value = data.get("CFBundleShortVersionString")
    return str(value) if value else None


def _installed_pyside() -> str | None:
    try:
        return metadata.version("PySide6")
    except metadata.PackageNotFoundError:
        return None


def check_environment(
    *,
    python_version: str | None = None,
    macos_version: str | None = None,
    pyside6_version: str | None = None,
    resolve_version: str | None = None,
) -> list[str]:
    """Return compatibility warnings (empty list = environment is supported)."""
    warnings: list[str] = []

    python = parse_version(python_version or platform.python_version())
    if python and not (MIN_PYTHON <= python[:2] < MAX_PYTHON):
        warnings.append(
            f"Python {python_version}: нужен {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+, "
            f"младше {MAX_PYTHON[0]}.{MAX_PYTHON[1]}"
        )

    check_macos = macos_version is not None or platform.system() == "Darwin"
    if check_macos:
        macos = parse_version(macos_version or platform.mac_ver()[0])
        if macos and not _at_least(macos, MIN_MACOS):
            warnings.append(
                f"macOS {macos_version or platform.mac_ver()[0]}: PySide6/Qt 6.12 "
                f"требует macOS {MIN_MACOS[0]}.{MIN_MACOS[1]}+"
            )

    pyside = parse_version(pyside6_version) if pyside6_version else parse_version(_installed_pyside() or "")
    if not pyside:
        warnings.append("PySide6 не установлен: GUI-зависимость недоступна")
    elif pyside[:2] != REQUIRED_PYSIDE:
        warnings.append(
            f"PySide6 {pyside6_version or '.'.join(map(str, pyside))}: проверена линия "
            f"{REQUIRED_PYSIDE[0]}.{REQUIRED_PYSIDE[1]}.x"
        )

    resolve = resolve_version if resolve_version is not None else detect_resolve_version()
    if resolve:
        version = parse_version(resolve)
        if version and not _at_least(version, MIN_RESOLVE):
            warnings.append(
                f"DaVinci Resolve {resolve}: нужен {MIN_RESOLVE[0]}.{MIN_RESOLVE[1]}+ "
                "(Scripting API и separateColorSpaceAndGamma)"
            )

    return warnings
