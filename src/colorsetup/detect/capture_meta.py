"""Capture-settings metadata reader (WB, lens, ISO, recording date).

Loaded lazily — only when the operator clicks a file in the video-files
table; the scan never touches this module.  Sources are the same proven
container tags used for colour detection, read read-only:

* DJI ``moov/meta`` keys — ``WhiteBalanceKelvin``, ``WhiteBalanceTintCc``,
  ``LensType`` (Osmo Pocket 4P);
* Blackmagic RAW slate — ``lens_type``, ``date_recorded``;
* Panasonic P2 ``ClipMain`` XML — ``ISOSensitivity``, ``CreationDate``.

Sony NRT XML carries no white-balance/focal fields (verified on a live a7S III
sample), so nothing is shown for it — no guessing.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Final

from .boxes import open_boxes, read_payload
from .qtmeta import read_metadata_keys

__all__ = ["capture_metadata"]

_KELVIN: Final = re.compile(r"com\.dji\.camera\.WhiteBalanceKelvin$")
_TINT_CC: Final = re.compile(r"com\.dji\.camera\.WhiteBalanceTintCc$")
_LENS_KEYS: Final = re.compile(r"com\.dji\.camera\.LensType$|^lens_type$")
_DATE_KEYS: Final = re.compile(r"^date_recorded$")
_ISO: Final = re.compile(r"<ISOSensitivity>\s*(\d+)\s*</ISOSensitivity>", re.IGNORECASE)
_P2_DATE: Final = re.compile(r"<CreationDate>\s*([^<\s]+)", re.IGNORECASE)


def capture_metadata(path: str | Path) -> dict[str, str]:
    """Human-readable capture settings for the inspector, ``{label: value}``."""
    p = Path(path)
    result: dict[str, str] = {}
    try:
        keys = read_metadata_keys(p)
    except OSError:
        keys = {}
    kelvin = next((v for k, v in keys.items() if _KELVIN.search(k)), None)
    tint = next((v for k, v in keys.items() if _TINT_CC.search(k)), None)
    if kelvin:
        wb = f"{kelvin} K"
        if tint:
            wb += f" ({tint} CC)"
        result["WB"] = wb
    lens = next((v for k, v in keys.items() if _LENS_KEYS.search(k)), None)
    if lens:
        result["Объектив"] = lens
    recorded = next((v for k, v in keys.items() if _DATE_KEYS.search(k)), None)
    if recorded:
        result["Дата съёмки"] = recorded.replace(":", "-", 2) if recorded.count(":") >= 2 else recorded
    result.update(_p2_xml(p))
    return result


def _p2_xml(p: Path) -> dict[str, str]:
    try:
        with p.open("rb") as fh:
            fh.seek(0, 2)
            end = fh.tell()
            for box in open_boxes(fh, 0, end):
                if box.btype != b"meta":
                    continue
                for inner in open_boxes(fh, box.payload + 4, box.end):
                    if inner.btype != b"xml " or inner.size > 1024 * 1024:
                        continue
                    text = read_payload(fh, inner).decode("utf-8", "replace")
                    if "P2:CameraMetadata" not in text and "Panasonic" not in text:
                        continue
                    out: dict[str, str] = {}
                    iso = _ISO.search(text)
                    if iso:
                        out["ISO"] = iso.group(1)
                    date = _P2_DATE.search(text)
                    if date:
                        out["Дата съёмки"] = date.group(1).split("T")[0]
                    return out
    except OSError:
        pass
    return {}
