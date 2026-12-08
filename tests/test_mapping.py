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
    res = map_detection(Detection("Sony", "x-log", "x-gamut", "nrt"))
    assert res.target is None and "неизвестная пара" in (res.skip_reason or "")


def test_proven_vendor_pairs() -> None:
    assert (
        map_detection(Detection("Panasonic", "v-log", "v-gamut", "p2-xml")).target
        == "Panasonic V-Gamut/V-Log"
    )
    assert map_detection(Detection("DJI", "d-log", "d-gamut", "djmd")).target == "DJI D-Gamut/D-Log"


def test_unmapped_profiles_have_explicit_reasons() -> None:
    dlogm = map_detection(Detection("DJI", "d-log-m", "d-gamut", "djmd"))
    assert dlogm.target is None and "D-Log M" in (dlogm.skip_reason or "")
    braw = map_detection(
        Detection(
            "Blackmagic",
            "bmd-film-gen5",
            "blackmagic-design",
            "braw-slate",
            note="Blackmagic Design Film Gen 5",
        )
    )
    assert braw.target is None and "BRAW" in (braw.skip_reason or "")


def test_incomplete_skipped() -> None:
    res = map_detection(Detection("Sony", "s-log3-cine", None, "nrt"))
    assert res.target is None and "неполный" in (res.skip_reason or "")


def test_not_detected() -> None:
    res = map_detection(Detection(None, None, None, None))
    assert res.target is None and "не обнаружен" in (res.skip_reason or "")
