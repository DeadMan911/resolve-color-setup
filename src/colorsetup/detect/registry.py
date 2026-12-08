"""Camera-family catalog: tier model + shipping status (ARCHITECTURE §5).

A family enters ``READY`` only when its detector is implemented and proven on
a live sample.  ``NEEDS_SAMPLE`` families show up in the GUI as disabled
checkboxes and in the CLI as warnings — never as silent skips or guesses.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

__all__ = ["FAMILIES", "FamilyInfo", "FamilyStatus"]


class FamilyStatus(StrEnum):
    READY = "ready"
    NEEDS_SAMPLE = "needs_sample"


@dataclass(frozen=True)
class FamilyInfo:
    family_id: str
    label: str
    tier: int  # 1: provable container tags; 2: needs a live sample first
    status: FamilyStatus
    default_enabled: bool  # QSettings default once the family is READY


FAMILIES: Mapping[str, FamilyInfo] = {
    "sony": FamilyInfo("sony", "Sony", 1, FamilyStatus.READY, True),
    # BMD: T1 candidate (colr/CICP container tags); live samples confirmed by
    # the owner 2026-12-08 — detector + validation are the next vendor task.
    "bmd": FamilyInfo("bmd", "Blackmagic", 1, FamilyStatus.NEEDS_SAMPLE, True),
    "dji": FamilyInfo("dji", "DJI", 2, FamilyStatus.NEEDS_SAMPLE, False),
    "canon": FamilyInfo("canon", "Canon", 2, FamilyStatus.NEEDS_SAMPLE, False),
    "panasonic": FamilyInfo("panasonic", "Panasonic", 2, FamilyStatus.NEEDS_SAMPLE, False),
    "fujifilm": FamilyInfo("fujifilm", "Fujifilm", 2, FamilyStatus.NEEDS_SAMPLE, False),
}
