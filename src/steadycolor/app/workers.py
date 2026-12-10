"""Minimal QThread worker: runs one callable and reports result/error."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QObject, QThread, Signal

__all__ = ["FunctionWorker"]


class FunctionWorker(QThread):
    """Run ``fn`` off the UI thread; emits exactly one of ``done``/``failed``."""

    done = Signal(object)
    failed = Signal(str)

    def __init__(self, fn: Callable[[], Any], parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._fn = fn

    def run(self) -> None:  # pragma: no cover - exercised through the window
        try:
            result = self._fn()
        except Exception as exc:  # noqa: BLE001 - surfaced in the status bar
            self.failed.emit(str(exc))
            return
        self.done.emit(result)
