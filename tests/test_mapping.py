"""Mapping table tests."""

from __future__ import annotations

from steadycolor.detect import Detection
from steadycolor.mapping import map_detection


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
    # Corrected twice 2026-12-12: no certified D-Log M pair in Resolve; the
    # former hybrid "DJI D-Gamut" normalizes to the D-Log pair (owner live
    # check: visibly wrong frames), and a bare "Rec.709" write leaves a
    # polluted Input Gamma untouched. The combined preset "Rec.709 (Scene)"
    # write is the live-probed repair (sets the gamma itself).
    assert dlogm.target == "Rec.709 (Scene)" and dlogm.skip_reason is None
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
    assert res.target is None and "не найден" in (res.skip_reason or "")


def test_dlog2_pair_mapping_is_explicit() -> None:
    """D-Log2: write-probed live on Resolve 21.2.1 (no sample file yet)."""
    res = map_detection(Detection("DJI", "d-log2", "d-gamut2", "dji-djmd"))
    assert res.target == "DJI D-Gamut2/D-Log2" and res.skip_reason is None


def test_unconfirmed_dji_profiles_skip_with_reason() -> None:
    for gamma in ("d-cinelike", "hlg"):
        det = map_detection(
            Detection("DJI", gamma, "d-gamut" if gamma == "d-cinelike" else "bt2020", "dji-djmd")
        )
        assert det.target is None and (det.skip_reason or "")
