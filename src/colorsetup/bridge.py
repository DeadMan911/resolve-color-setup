"""Minimal DaVinci Resolve Scripting bridge (connect + current project).

Vendored (slimmed) from gimbal-stability commit eca1446
(`src/gimbal_stability/resolve_bridge.py`, connection part only, 2026-12-08).
This project needs no timelines, no OTIO, no numpy — only a live application
object and the current project.
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path
from typing import Any, Final

__all__ = ["BridgeError", "connect", "current_project", "resolve_available"]

logger = logging.getLogger(__name__)

_SCRIPT_PATHS: Final[tuple[str, str]] = (
    "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting",
    "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules",
)
_SCRIPT_LIB: Final[str] = str(
    Path("/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/fusionscript.so")
)


class BridgeError(RuntimeError):
    """Connection problem with a machine-readable ``kind``."""

    def __init__(self, message: str, *, kind: str = "api") -> None:
        super().__init__(message)
        self.kind = kind


def _ensure_script_paths() -> None:
    api = os.environ.get("RESOLVE_SCRIPT_API", _SCRIPT_PATHS[0])
    modules = os.environ.get("RESOLVE_SCRIPT_MODULES", _SCRIPT_PATHS[1])
    os.environ.setdefault("RESOLVE_SCRIPT_API", api)
    os.environ.setdefault("RESOLVE_SCRIPT_LIB", _SCRIPT_LIB)
    for path in (modules, api):
        if path and path not in sys.path:
            sys.path.insert(0, path)


def _script_module() -> Any:
    try:
        import DaVinciResolveScript as dvr
    except Exception:  # noqa: BLE001 - first import attempt is expected to fail
        _ensure_script_paths()
        try:
            import DaVinciResolveScript as dvr
        except Exception as exc:  # noqa: BLE001
            raise BridgeError(
                "Не найден модуль DaVinciResolveScript. Установите DaVinci Resolve "
                "Studio или задайте RESOLVE_SCRIPT_API / RESOLVE_SCRIPT_LIB.",
                kind="not_running",
            ) from exc
    return dvr


def connect() -> Any:
    """Return the Resolve application object or raise a precise error."""
    dvr = _script_module()
    try:
        resolve = dvr.scriptapp("Resolve")
    except Exception as exc:  # noqa: BLE001
        raise BridgeError(
            "Не удалось подключиться к DaVinci Resolve. Запустите Resolve и повторите.",
            kind="not_running",
        ) from exc
    if resolve is None:
        raise BridgeError(
            "DaVinci Resolve не запущен (или внешний scripting недоступен). Запустите Resolve и повторите.",
            kind="not_running",
        )
    try:
        if not bool(resolve.IsStudio()):
            raise BridgeError(
                "DaVinci Resolve Free: внешний scripting доступен только в Studio.",
                kind="free_edition",
            )
    except BridgeError:
        raise
    except Exception:  # noqa: BLE001 - older builds may not expose IsStudio()
        logger.warning("Resolve.IsStudio() unavailable; assuming Studio", exc_info=True)
    return resolve


def resolve_available() -> bool:
    """Best-effort availability probe used by the GUI (never raises)."""
    try:
        connect()
        return True
    except Exception:  # noqa: BLE001
        return False


def current_project(resolve: Any) -> Any:
    project = resolve.GetProjectManager().GetCurrentProject()
    if project is None:
        raise BridgeError("В Resolve нет открытого проекта. Откройте проект и повторите.", kind="not_running")
    return project
