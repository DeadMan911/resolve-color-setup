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
from threading import Event

from .detect import Detection, detect
from .mapping import HYBRID_WRITES, map_detection
from .pool_write import (
    COMBINED_PRESETS,
    ICS_GAMMA_PROPERTY,
    ICS_PROPERTY,
    OpSetInputColorSpace,
    PoolClipHandle,
    PoolWritePlan,
    build_plan,
)

__all__ = ["ALREADY_CORRECT", "ALREADY_SET", "AutocolorRow", "build_autocolor_plan", "video_clips"]

# Keep in sync with steadycolor.app.window (row summary counters).
ALREADY_SET = "уже заполнено"
ALREADY_CORRECT = "уже верно"

# Media pool holds timelines, stills and audio too; ICS metadata exists only
# for video clips.  Resolve marks the type in GetClipProperty("Type")
# ("Video" / "Timeline" / "Still" / "Audio"); the suffix check is the fallback
# for API variants that omit the property.
VIDEO_SUFFIXES = frozenset({".mp4", ".mov", ".mxf", ".braw"})


def video_clips(clips: Mapping[str, PoolClipHandle]) -> dict[str, PoolClipHandle]:
    """Pool clips that can carry an Input Color Space (video media only).

    Resolve 21.2.1 reports ``Type`` as ``Video``, ``Video + Audio`` (real
    camera media), ``Timeline``, ``Still`` or ``Audio`` — anything containing
    "Video" is media we can plan; the rest is dropped.
    """
    out: dict[str, PoolClipHandle] = {}
    for name, clip in clips.items():
        try:
            clip_type = str(clip.get_property("Type") or "")
        except Exception:  # noqa: BLE001 - absent property on mocks
            clip_type = ""
        if clip_type:
            if "video" not in clip_type.lower():
                continue
        elif not name.lower().endswith(tuple(VIDEO_SUFFIXES)):
            continue
        out[name] = clip
    return out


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
    cancel_event: Event | None = None,
) -> tuple[PoolWritePlan, list[AutocolorRow]]:
    """Plan Input Color Space writes for pool clips with known file paths.

    ``enabled_families`` restricts the detector registry (None = every
    registered detector); see :mod:`steadycolor.detect.registry`.

    ``only_empty=False`` corrects wrong values as well: a clip whose current
    value already equals the detected target is skipped as ``уже верно``, so
    re-running an apply is idempotent.
    """
    probe = detector or partial(detect, enabled_families=enabled_families)
    ops: list[OpSetInputColorSpace] = []
    rows: list[AutocolorRow] = []
    skips: list[str] = []
    for name, clip in clips.items():
        if cancel_event is not None and cancel_event.is_set():
            skips.append("сканирование прервано пользователем")
            break
        current = clip.get_property(ICS_PROPERTY)
        path = paths.get(name, "")
        if only_empty and current:
            rows.append(AutocolorRow(name, current, None, None, None, None, ALREADY_SET))
            continue
        if not path:
            rows.append(AutocolorRow(name, current, None, None, None, None, "файл не найден на диске"))
            skips.append(f"{name}: файл не найден на диске")
            continue
        det: Detection = probe(path)
        result = map_detection(det)
        vendor = det.vendor if det.detected else None
        already, skip_note = _matches_target(clip, current, result.target)
        if already:
            rows.append(AutocolorRow(name, current, vendor, det.gamma, det.primaries, None, ALREADY_CORRECT))
            continue
        if skip_note is not None:
            # Hybrid normalization mismatch: honest skip, never a doomed write.
            rows.append(AutocolorRow(name, current, vendor, det.gamma, det.primaries, None, skip_note))
            skips.append(f"{name}: {skip_note}")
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


def _matches_target(clip: PoolClipHandle, current: str, target: str | None) -> tuple[bool, str | None]:
    """Idempotency check including Resolve's hybrid-write readback normalization.

    Returns ``(already_correct, skip_note)``.  ``skip_note`` is set only when
    the state matches the normalized pair but the Input Gamma is wrong — a
    gamma cannot be fixed through the API (standalone writes are refused), so
    the row is skipped with an explicit manual-action reason instead of a
    write that would silently keep the wrong gamma. Combined-preset targets
    (``COMBINED_PRESETS``) are exempt: their write sets the gamma itself, so
    a wrong gamma plans a fixing write instead of a skip.
    """
    if target is None:
        return False, None
    if target in COMBINED_PRESETS:
        gamma = clip.get_property(ICS_GAMMA_PROPERTY)
        if current == target and (not gamma or gamma == "Rec.709"):
            return True, None
        return False, None
    if "/" not in target:
        # Bare-gamut (separate-mode) writes leave Input Gamma untouched, so a
        # wrong current gamma would silently survive the write. Expected
        # gamma for the bare targets in use today ("Rec.709" — Cinelike-D and
        # D-Log M) is Rec.709; HYBRID_WRITES carries it for "DJI D-Gamut".
        # An empty gamma (mocks / API variants) is not treated as wrong —
        # real Resolve always reports one on fresh imports.
        expected_gamma = HYBRID_WRITES.get(target, ("", "Rec.709"))[1]
        gamma = clip.get_property(ICS_GAMMA_PROPERTY)
        if gamma and gamma != expected_gamma:
            return False, (
                f"Input Gamma = {gamma!r} — для записи «{target}» нужна «{expected_gamma}», "
                "а гамма отдельно через API не пишется; выставьте пару вручную в UI"
            )
    if current == target:
        return True, None
    hybrid = HYBRID_WRITES.get(target)
    if hybrid is None or current != hybrid[0]:
        return False, None
    gamma = clip.get_property(ICS_GAMMA_PROPERTY)
    if gamma == hybrid[1]:
        return True, None
    return False, (
        f"ICS уже нормализован Resolve в «{hybrid[0]}», но Input Gamma = {gamma!r} — "
        "гамма отдельно через API не пишется; выставьте пару вручную в UI"
    )
