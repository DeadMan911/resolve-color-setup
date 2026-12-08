"""GUI entry point: ``colorsetup-gui`` (or ``python -m colorsetup.app``)."""

from __future__ import annotations

import sys
from collections.abc import Sequence

from PySide6.QtWidgets import QApplication

from .theme import apply_theme
from .window import MainWindow

__all__ = ["main"]


def main(argv: Sequence[str] | None = None) -> int:
    app = QApplication(list(argv) if argv is not None else sys.argv)
    app.setApplicationName("ColorSetup")
    app.setOrganizationName("ColorSetup")
    apply_theme(app)
    window = MainWindow()
    window.resize(1100, 680)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
