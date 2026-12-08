"""PyInstaller entry point for the ColorSetup .app bundle.

PyInstaller executes the entry script as a top-level module, so
``colorsetup.app.main`` (which uses relative imports) cannot be the analysis
target directly — this thin launcher imports it as a package member.
"""

from __future__ import annotations

from colorsetup.app.main import main

if __name__ == "__main__":
    raise SystemExit(main())
