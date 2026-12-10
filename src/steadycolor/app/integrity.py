"""Anti-tamper gate: the frozen bundle must keep its valid code signature.

The release ``.app`` is ad-hoc code-signed at build time (PyInstaller BUNDLE
step).  Any modification of the bundle's contents — swapping modules, resources
or the Info.plist — invalidates the signature, so verifying it at startup is a
practical tamper check without an Apple Developer certificate:

* valid signature → the app runs normally;
* broken signature → writes are blocked and the status bar explains why.

Source runs (``sys.frozen`` false) and non-macOS platforms are exempt (there is
no bundle to verify; the Windows port is a later milestone).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Final

__all__ = ["integrity_status"]

_OK: Final[tuple[bool, str]] = (True, "")


def integrity_status() -> tuple[bool, str]:
    """Verify the frozen bundle's code signature. ``(ok, note)``; ok=True by default."""
    if not getattr(sys, "frozen", False):
        return _OK  # source run: nothing to verify
    if sys.platform != "darwin":
        return True, "integrity check is not implemented on this platform yet"
    bundle = _bundle_root()
    if bundle is None:
        return _OK
    try:
        proc = subprocess.run(
            ["codesign", "--verify", "--deep", "--strict", str(bundle)],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False, "codesign failed to run — integrity cannot be verified"
    if proc.returncode == 0:
        return _OK
    note = (proc.stderr or proc.stdout or "signature verification failed").strip().splitlines()[0]
    return False, note


def _bundle_root() -> Path | None:
    """``…/SteadyColor.app`` for the frozen macOS binary, or ``None``."""
    exe = Path(sys.executable).resolve()
    for parent in exe.parents:
        if parent.suffix == ".app":
            return parent
    return None
