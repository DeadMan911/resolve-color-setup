"""Mapping from detected capture profiles to Resolve Input Color Space values.

Only pairs proven on real files (or Resolve's own naming) live here; everything
else is skipped with a reason.  Extending = add a row + a test with a sample.
"""

from __future__ import annotations

from typing import Final

from .detect import Detection

__all__ = ["PROFILE_TO_ICS", "STANDARD_GAMMAS", "map_detection", "MappingResult"]

PROFILE_TO_ICS: Final[dict[tuple[str, str], str]] = {
    ("s-log3-cine", "s-gamut3-cine"): "S-Gamut3.Cine/S-Log3",
    ("s-log3", "s-gamut3"): "S-Gamut3/S-Log3",
    ("s-log2", "s-gamut"): "S-Gamut/S-Log2",
}
STANDARD_GAMMAS: Final[frozenset[str]] = frozenset({"rec709", "rec-709", "bt709"})


class MappingResult:
    __slots__ = ("target", "skip_reason")

    def __init__(self, target: str | None, skip_reason: str | None) -> None:
        self.target = target
        self.skip_reason = skip_reason


def map_detection(det: Detection) -> MappingResult:
    if not det.detected:
        return MappingResult(None, det.skip_reason or "профиль не обнаружен в файле")
    if det.gamma in STANDARD_GAMMAS:
        return MappingResult(None, "стандартный профиль (Rec.709) — не трогаем")
    if det.gamma is None or det.primaries is None:
        return MappingResult(None, f"неполный профиль: gamma={det.gamma} primaries={det.primaries}")
    target = PROFILE_TO_ICS.get((det.gamma, det.primaries))
    if target is None:
        return MappingResult(None, f"неизвестная пара gamma={det.gamma} primaries={det.primaries}")
    return MappingResult(target, None)
