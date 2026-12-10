"""Blackmagic RAW detector: the slate in the tail-placed ``moov`` box.

BRAW is a QuickTime derivative: ``wide`` + ``mdat`` at the head, ``moov`` at the
tail.  ``moov/meta`` (QuickTime flavour, no version field) holds:

* ``camera_type`` — e.g. ``Blackmagic Pocket Cinema Camera 4K``;
* ``viewing_gamma`` — e.g. ``Blackmagic Design Film``;
* ``viewing_gamut`` — e.g. ``Blackmagic Design``;
* ``viewing_bmdgen`` — generation number (5 here).

Detection only: Resolve assigns the BRAW generation itself from these tags
(live check 2026-12-08: ``Input Color Space`` = ``Blackmagic Design Broadcast
Film Gen 4``, ``Input Gamma`` = ``Blackmagic Design Film Gen 5``), and forcing a
combined-mode write changes the gamma to a gamut name.  The planner therefore
reports the profile and skips the write; see :mod:`steadycolor.mapping`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

from . import Detection, register
from .boxes import find_tail_box
from .qtmeta import read_metadata_keys

__all__ = ["BmdRawDetector", "detect_profile"]

_GAMMA_NAMES: Final[dict[str, str]] = {
    "blackmagic design film": "Film",
    "blackmagic design video": "Video",
    "blackmagic design extended video": "Extended Video",
    "blackmagic design broadcast film": "Broadcast Film",
}


def _generation(keys: dict[str, str]) -> str:
    raw = keys.get("viewing_bmdgen", "")
    if not raw:
        return ""
    try:
        data = raw.encode("latin-1")
    except UnicodeEncodeError:
        return ""
    if not 1 <= len(data) <= 4:
        return ""
    return str(int.from_bytes(data, "big"))


def _token(gamma: str | None, gen: str) -> str | None:
    if not gamma:
        return None
    name = _GAMMA_NAMES.get(gamma.strip().lower())
    if name is None:
        return None
    slug = name.lower().replace(" ", "-")
    return f"bmd-{slug}-gen{gen}" if gen else f"bmd-{slug}"


def _read_keys(path: Path) -> dict[str, str]:
    keys = read_metadata_keys(path)
    if "viewing_gamma" in keys or "viewing_gamut" in keys:
        return keys
    if path.suffix.lower() != ".braw":
        return keys
    moov = find_tail_box(path, b"moov")
    if moov is None:
        return keys
    return read_metadata_keys(path, start=moov)


def detect_profile(path: str | Path) -> tuple[str | None, str | None, str | None] | None:
    """Return ``(gamma_token, gamut_token, note)`` for a BRAW file, or ``None``."""
    p = Path(path)
    keys = _read_keys(p)
    gamma_text = keys.get("viewing_gamma")
    gamut_text = keys.get("viewing_gamut")
    if not gamma_text and not gamut_text:
        return None
    if "manufacturer" in keys and "Blackmagic" not in (keys.get("manufacturer") or ""):
        return None
    gen = _generation(keys)
    gamma = _token(gamma_text, gen)
    gamut = gamut_text.strip().lower().replace(" ", "-") if gamut_text else None
    note_parts = [gamma_text.strip()] if gamma_text else []
    if gen:
        note_parts.append(f"Gen {gen}")
    note = " ".join(note_parts) or None
    return gamma, gamut, note


class BmdRawDetector:
    vendor = "Blackmagic"
    family_id = "bmd"

    def detect(self, path: Path) -> Detection:
        profile = detect_profile(path)
        if profile is None:
            return Detection(None, None, None, None)
        gamma, gamut, note = profile
        return Detection("Blackmagic", gamma, gamut, "braw-slate", note=note)


register(BmdRawDetector())
