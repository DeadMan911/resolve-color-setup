"""GUI entry point: ``steadycolor-gui`` (or ``python -m steadycolor.app``)."""

from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from .theme import apply_theme
from .window import MainWindow


def _icon_path() -> Path | None:
    if getattr(sys, "frozen", False):
        candidate = Path(sys.executable).parent.parent / "Resources" / "AppIcon.icns"
        return candidate if candidate.exists() else None
    candidate = Path(__file__).resolve().parents[2] / "resources" / "AppIcon.icns"
    return candidate if candidate.exists() else None


__all__ = ["main"]


def main(argv: Sequence[str] | None = None) -> int:
    app = QApplication(list(argv) if argv is not None else sys.argv)
    app.setApplicationName("SteadyColor")
    app.setOrganizationName("SteadyColor")
    icon = _icon_path()
    if icon is not None:
        app.setWindowIcon(QIcon(str(icon)))
    apply_theme(app)
    window = MainWindow()
    window.resize(1100, 680)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
