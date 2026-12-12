"""Mapping from detected capture profiles to Resolve Input Color Space values.

Only pairs proven on real files *and* accepted by a live Resolve (set + read
back through the ``separateColorSpaceAndGamma`` 1→0→1 switch) live here;
everything else is skipped with a reason.  Live verification matrix:
docs/version-matrix.md §5.1.

Extending = one row + a test with a sample and a live probe.
"""

from __future__ import annotations

from typing import Final

from .detect import Detection

__all__ = [
    "HYBRID_WRITES",
    "PROFILE_TO_ICS",
    "SKIP_REASONS",
    "STANDARD_GAMMAS",
    "map_detection",
    "MappingResult",
]

PROFILE_TO_ICS: Final[dict[tuple[str, str], str]] = {
    ("s-log3-cine", "s-gamut3-cine"): "S-Gamut3.Cine/S-Log3",
    ("s-log3", "s-gamut3"): "S-Gamut3/S-Log3",
    ("s-log2", "s-gamut"): "S-Gamut/S-Log2",
    # Panasonic GH7 V-Log: writes ICS *and* sets Input Gamma "Panasonic V-Log"
    # (live, 2026-12-08).
    ("v-log", "v-gamut"): "Panasonic V-Gamut/V-Log",
    # DJI D-Log: writes ICS and Input Gamma "DJI D-Log" (Osmo Pocket 4P handle).
    ("d-log", "d-gamut"): "DJI D-Gamut/D-Log",
    # DJI D-Log2: the only other DJI pair Resolve 21.2.1 accepts (probed live
    # 2026-12-08 on an Osmo Nano clip; sets Input Gamma "DJI D-Log2").
    ("d-log2", "d-gamut2"): "DJI D-Gamut2/D-Log2",
    # DJI D-Log M -> combined preset "Rec.709 (Scene)" (corrected twice,
    # 2026-12-12). Resolve 21.2.1 has no certified D-Log M pair: the live
    # probe rejects "DJI D-Gamut/D-Log M" (docs/version-matrix.md §5.1), and
    # the former hybrid "DJI D-Gamut" write normalizes its readback to
    # "DJI D-Gamut/D-Log" — DJI's older transfer, not D-Log M's (owner live
    # check: visibly wrong frames). A bare "Rec.709" write was also tried
    # and rejected the same day: in separate mode it leaves a polluted
    # Input Gamma ("DJI D-Log") untouched. The combined preset write is the
    # live-probed fix (2026-12-12, Mavic 3 Pro / Avata 2 samples): writing
    # "Rec.709 (Scene)" in combined mode + restoring the project mode
    # repairs the gamma to Rec.709. Caveat: the IG readback taken while
    # still in combined mode is stale — judge it after the restore.
    ("d-log-m", "d-gamut"): "Rec.709 (Scene)",
    # Rec.2020 SDR from colr/CICP tags: pair string verified live on a real
    # iPhone HDR sample import path (write accepted, readback exact); the
    # paired gamma is Rec.709 — correct for SDR Rec.2020 scene content.
    ("rec709", "bt2020"): "Rec.2020 (Scene)",
    # Panasonic Cinelike-D (P2 `CINELIKE_D`, gamut BT.709; live GH5 sample
    # 2026-12-12): per the GH5 manual Cinelike D is a film-like gamma curve
    # with priority on dynamic range — not log — recorded into BT.709
    # primaries, so the closest color space is plain Rec.709.  "Rec.709" is
    # a live write-probe-proven bare-gamut target (§5.1: accepted in
    # separate mode; Input Gamma stays Rec.709 as on fresh imports).  Its
    # readback normalization is not live-verified yet: a re-run may replan
    # the same value (write accepted, state unchanged).
    ("cinelike-d", "bt709"): "Rec.709",
}
# Hybrid (bare-gamut) write targets: Resolve takes them only in separate mode
# (separateColorSpaceAndGamma=1), normalizes the ICS readback to the pair name
# and leaves Input Gamma untouched — so the gamma must already be the expected
# one (fresh imports carry Rec.709).  Verified live 2026-12-08: combined-mode
# write of "DJI D-Gamut" is rejected; separate-mode write is accepted.
HYBRID_WRITES: Final[dict[str, tuple[str, str]]] = {
    # target ICS -> (Resolve readback normalization, expected Input Gamma)
    "DJI D-Gamut": ("DJI D-Gamut/D-Log", "Rec.709"),
}
STANDARD_GAMMAS: Final[frozenset[str]] = frozenset({"rec709", "rec-709", "bt709"})
# Profiles that are proven but must not be written, with the reason the report
# shows.  Never invent an ICS string: Resolve rejects unknown combinations.
SKIP_REASONS: Final[dict[tuple[str, str], str]] = {
    ("d-cinelike", "d-gamut"): "DJI D-Cinelike: ICS не подтверждён живой проверкой",
    ("hlg", "bt2020"): (
        "HLG/BT.2020: Resolve на импорте сам ставит пару Rec.2020 (Scene) + Rec.2100 HLG; "
        "запись ICS сбросит гамму в Rec.709 — выставьте пару вручную при необходимости"
    ),
    ("pq", "bt2020"): ("HDR PQ из colr/CICP: строка ICS не подтверждена живой проверкой — не пишем"),
    # Sony Cine4: live a7S III / a7 IV files (2026-12-12, NRT value `ex-cine4`)
    # prove the detection.  Sony's Help Guide puts Cine4 among the Cine gamma
    # curves (separate from S-Log2/S-Log3), with primaries chosen by Color
    # Mode — S-Gamut3.Cine in the live sample, i.e. wide, not Rec.709.  No
    # exact ICS pair exists in Resolve, and writing `S-Gamut3.Cine/S-Log3`
    # would apply the wrong transfer curve, so the row is skipped, never
    # guessed.  Sources: Sony Help Guide (Gamma/Color Mode), report §V2.
    ("ex-cine4", "s-gamut3-cine"): (
        "Sony Cine4: кривая не S-Log, примарисы S-Gamut3.Cine — точной пары ICS в Resolve "
        "нет (S-Log3 — чужая передаточная кривая); назначьте профиль вручную при необходимости"
    ),
}

_BMD_PREFIX: Final[str] = "bmd-"


class MappingResult:
    __slots__ = ("target", "skip_reason")

    def __init__(self, target: str | None, skip_reason: str | None) -> None:
        self.target = target
        self.skip_reason = skip_reason


def map_detection(det: Detection) -> MappingResult:
    if not det.detected:
        return MappingResult(None, det.skip_reason or "профиль не найден в файле")
    if det.gamma and det.gamma.startswith(_BMD_PREFIX):
        label = det.note or det.gamma.replace(_BMD_PREFIX, "").replace("-", " ")
        return MappingResult(
            None,
            f"BRAW: Resolve сам применяет «{label}» из метаданных — запись ICS не нужна",
        )
    if det.gamma in STANDARD_GAMMAS:
        return MappingResult(None, "стандартный профиль (Rec.709) — не трогаем")
    if det.gamma is None or det.primaries is None:
        return MappingResult(None, f"неполный профиль: gamma={det.gamma} primaries={det.primaries}")
    pair = (det.gamma, det.primaries)
    known_skip = SKIP_REASONS.get(pair)
    if known_skip is not None:
        return MappingResult(None, known_skip)
    target = PROFILE_TO_ICS.get(pair)
    if target is None:
        return MappingResult(None, f"неизвестная пара gamma={det.gamma} primaries={det.primaries}")
    return MappingResult(target, None)
