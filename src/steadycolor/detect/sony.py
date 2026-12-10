"""Sony detector: NRT XML (``nrtm`` / top-level ``meta``) gamma + primaries.

Scanner vendored from gimbal-stability commit 0314d77
(`src/gimbal_stability/sony_nrt.py`, 2026-12-08) as :mod:`sony_scan`.
"""

from __future__ import annotations

from pathlib import Path

from . import Detection, register, sony_scan

__all__ = ["SonyNrtDetector"]


class SonyNrtDetector:
    vendor = "Sony"
    family_id = "sony"

    def detect(self, path: Path) -> Detection:
        profile = sony_scan.detect_profile(path)
        if not profile.detected:
            return Detection(None, None, None, None)
        return Detection("Sony", profile.gamma, profile.primaries, profile.source)


register(SonyNrtDetector())
