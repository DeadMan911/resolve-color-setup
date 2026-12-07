"""Vendor detector registry.

A detector reads *container/file* metadata (never pixels) and reports the
capture gamma/primaries it can prove.  Unknown means unknown: detectors return
``detected=False`` and the planner skips the clip with a human-readable reason.
Adding a vendor = one module + one registry entry + tests with a real sample.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Final, Protocol

__all__ = ["Detection", "Detector", "REGISTRY", "detect", "register"]


@dataclass(frozen=True)
class Detection:
    vendor: str | None
    gamma: str | None
    primaries: str | None
    source: str | None  # e.g. 'nrt' (container NRT XML), 'colr', 'xmp'

    @property
    def detected(self) -> bool:
        return self.gamma is not None or self.primaries is not None


EMPTY: Final[Detection] = Detection(None, None, None, None)


class Detector(Protocol):
    vendor: str

    def detect(self, path: Path) -> Detection: ...


_REGISTRY: list[Detector] = []


def register(detector: Detector) -> Detector:
    _REGISTRY.append(detector)
    return detector


def registry() -> tuple[Detector, ...]:
    return tuple(_REGISTRY)


def detect(path: str | Path) -> Detection:
    """First detector that proves a profile wins; otherwise ``EMPTY``."""
    p = Path(path)
    for det in _REGISTRY:
        try:
            result = det.detect(p)
        except OSError:
            continue
        if result.detected:
            return result
    return EMPTY


# ---- built-in vendors (import order = priority) ---------------------------
from . import sony as _sony  # noqa: E402,F401  (registry side effects)

REGISTRY = registry
