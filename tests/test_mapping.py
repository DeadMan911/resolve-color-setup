"""Mapping table tests."""

from __future__ import annotations

from colorsetup.detect import Detection
from colorsetup.mapping import map_detection


def test_known_pairs() -> None:
    det = Detection("Sony", "s-log3-cine", "s-gamut3-cine", "nrt")
    assert map_detection(det).target == "S-Gamut3.Cine/S-Log3"
    assert map_detection(Detection("Sony", "s-log3", "s-gamut3", "nrt")).target == "S-Gamut3/S-Log3"
    assert map_detection(Detection("Sony", "s-log2", "s-gamut", "nrt")).target == "S-Gamut/S-Log2"


def test_standard_skipped() -> None:
    res = map_detection(Detection("Sony", "rec709", "rec709", "nrt"))
    assert res.target is None and "стандартный" in (res.skip_reason or "")


def test_unknown_skipped() -> None:
    res = map_detection(Detection("Sony", "hlg", "bt2020", "nrt"))
    assert res.target is None and "неизвестная пара" in (res.skip_reason or "")


def test_incomplete_skipped() -> None:
    res = map_detection(Detection("Sony", "s-log3-cine", None, "nrt"))
    assert res.target is None and "неполный" in (res.skip_reason or "")


def test_not_detected() -> None:
    res = map_detection(Detection(None, None, None, None))
    assert res.target is None and "не обнаружен" in (res.skip_reason or "")
