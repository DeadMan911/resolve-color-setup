"""Auto-colour plan builder: Input Color Space from container metadata.

v1 semantics (committee 2026-12-08, owner-approved):
* only clips whose ``Input Color Space`` is empty are touched;
* only profiles with a confirmed mapping are written;
* unknown / standard (Rec.709) profiles are skipped with a human-readable
  reason that lands in the dry-run report.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from functools import partial

from .detect import Detection, detect
from .mapping import map_detection
from .pool_write import (
    ICS_PROPERTY,
    OpSetInputColorSpace,
    PoolClipHandle,
    PoolWritePlan,
    build_plan,
)

__all__ = ["ALREADY_CORRECT", "ALREADY_SET", "AutocolorRow", "build_autocolor_plan"]

# Keep in sync with colorsetup.app.window (row summary counters).
ALREADY_SET = "уже выставлено"
ALREADY_CORRECT = "уже верно"


@dataclass(frozen=True)
class AutocolorRow:
    """Dry-run / report row for one clip."""

    clip: str
    current: str
    vendor: str | None
    detected_gamma: str | None
    detected_primaries: str | None
    planned: str | None
    skip_reason: str | None


def build_autocolor_plan(
    clips: Mapping[str, PoolClipHandle],
    paths: Mapping[str, str],
    *,
    only_empty: bool = True,
    enabled_families: frozenset[str] | None = None,
    detector=None,
) -> tuple[PoolWritePlan, list[AutocolorRow]]:
    """Plan Input Color Space writes for pool clips with known file paths.

    ``enabled_families`` restricts the detector registry (None = every
    registered detector); see :mod:`colorsetup.detect.registry`.

    ``only_empty=False`` corrects wrong values as well: a clip whose current
    value already equals the detected target is skipped as ``уже верно``, so
    re-running an apply is idempotent.
    """
    probe = detector or partial(detect, enabled_families=enabled_families)
    ops: list[OpSetInputColorSpace] = []
    rows: list[AutocolorRow] = []
    skips: list[str] = []
    for name, clip in clips.items():
        current = clip.get_property(ICS_PROPERTY)
        path = paths.get(name, "")
        if only_empty and current:
            rows.append(AutocolorRow(name, current, None, None, None, None, ALREADY_SET))
            continue
        if not path:
            rows.append(AutocolorRow(name, current, None, None, None, None, "нет пути к файлу"))
            skips.append(f"{name}: нет пути к файлу")
            continue
        det: Detection = probe(path)
        result = map_detection(det)
        vendor = det.vendor if det.detected else None
        if result.target is not None and current == result.target:
            rows.append(AutocolorRow(name, current, vendor, det.gamma, det.primaries, None, ALREADY_CORRECT))
            continue
        rows.append(
            AutocolorRow(
                name,
                current,
                vendor,
                det.gamma,
                det.primaries,
                result.target,
                result.skip_reason,
            )
        )
        if result.target is None:
            skips.append(f"{name}: {result.skip_reason}")
            continue
        ops.append(OpSetInputColorSpace(clip=name, value=result.target))
    return build_plan(ops, skips), rows
