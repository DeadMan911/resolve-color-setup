"""Pool-level write layer for DaVinci Resolve (media pool items).

Vendored from gimbal-stability commit eca1446
(`src/gimbal_stability/resolve_pool_write.py`, 2026-12-08).  Keep in sync via
tools/sync_core.py; divergences must be recorded in docs/ARCHITECTURE.md.

Companion to :mod:`resolve_apply` (timeline-level, MCP transport): this module
writes to **media pool items** through the official Scripting API
(:mod:`steadycolor.bridge` transport) — clip colours, keywords/metadata, duration
markers and Input Color Space — with the safety protocol fixed by the
2026-12-08 committee:

* plan/execute/report split, dry-run by default (``apply=False``);
* a before/after **ledger** for every executed op (revertible);
* Input Color Space writes happen only inside a temporary
  ``separateColorSpaceAndGamma`` 1→0→1 switch, restored in ``finally``;
* project guard: RCM v2 + auto colour management off, otherwise refuse.

The module is Resolve-free for tests: everything goes through the
:class:`PoolClipHandle` protocol and a mockable :class:`PoolSession`.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from threading import Event
from typing import Any, Final, Protocol

from . import bridge

__all__ = [
    "COMBINED_PRESETS",
    "ICS_GAMMA_PROPERTY",
    "ICS_PROPERTY",
    "PROJECT_ICS",
    "POOL_WRITE_GUARD_ERROR",
    "PoolClipHandle",
    "PoolSession",
    "PoolWriteGuardError",
    "PoolOp",
    "OpSetColor",
    "OpClearColor",
    "OpAddMarker",
    "OpDeleteMarker",
    "OpSetMetadata",
    "OpSetInputColorSpace",
    "PoolWritePlan",
    "ExecutionReport",
    "LedgerRow",
    "build_plan",
    "execute_plan",
    "revert_ledger",
]

ICS_PROPERTY: Final[str] = "Input Color Space"
# Resolve's "inherit from project settings" value.  It is readable but cannot be
# written back through SetClipProperty (all spellings rejected, verified live on
# Resolve 21.2.1, 2026-12-08), so undo must say so instead of failing silently.
PROJECT_ICS: Final[str] = "Project"
ICS_GAMMA_PROPERTY: Final[str] = "Input Gamma"
SEPARATE_MODE_SETTING: Final[str] = "separateColorSpaceAndGamma"
# Preset names Resolve accepts in combined mode even though they contain no
# "/": writing one sets color space *and* Input Gamma (live probe
# 2026-12-12, separate-mode project: combined "Rec.709 (Scene)" write +
# mode restore repaired IG="DJI D-Log" -> "Rec.709" on a DJI drone sample;
# the IG readback taken *while* still in combined mode is stale, the
# restored separate-mode readback is the truthful one).
COMBINED_PRESETS: Final[frozenset[str]] = frozenset({"Rec.709 (Scene)"})


def _is_combined_value(value: str) -> bool:
    """True when an ICS value uses the combined-mode write protocol."""
    return "/" in value or value in COMBINED_PRESETS


GUARDED_COLOR_SCIENCE: Final[str] = "davinciYRGBColorManagedv2"
POOL_WRITE_GUARD_ERROR: Final[str] = (
    "Авто-запись в медиапул разрешена только для проекта DaVinci YRGB Color Managed v2 "
    "с выключенным auto color management (проверено живьём 2026-12-08)."
)


class PoolWriteGuardError(RuntimeError):
    """Project settings do not allow safe pool writes."""


@dataclass(frozen=True)
class OpSetColor:
    clip: str
    color: str


@dataclass(frozen=True)
class OpClearColor:
    clip: str


@dataclass(frozen=True)
class OpAddMarker:
    clip: str
    frame: int
    color: str
    name: str
    note: str
    duration: int
    custom_data: str


@dataclass(frozen=True)
class OpDeleteMarker:
    clip: str
    custom_data: str


@dataclass(frozen=True)
class OpSetMetadata:
    clip: str
    key: str
    value: str


@dataclass(frozen=True)
class OpSetInputColorSpace:
    clip: str
    value: str
    # Write protocol is derived from the value shape (verified live on Resolve
    # 21.2.1, 2026-12-08):
    #   "Gamut/Gamma" pair  -> combined mode (separateColorSpaceAndGamma=0),
    #                         Resolve sets the paired Input Gamma itself;
    #   combined preset     -> same combined protocol despite having no "/"
    #                         (COMBINED_PRESETS; live-probed 2026-12-12: the
    #                         "Rec.709 (Scene)" preset write in combined mode
    #                         also repairs a polluted Input Gamma);
    #   bare "Gamut"        -> separate mode (=1) hybrid write: only the color
    #                         space changes, Input Gamma is left untouched
    #                         (standalone gamma writes are refused by Resolve).


PoolOp = OpSetColor | OpClearColor | OpAddMarker | OpDeleteMarker | OpSetMetadata | OpSetInputColorSpace


class PoolClipHandle(Protocol):
    """Minimal media-pool item surface used by the write layer."""

    name: str

    def get_property(self, key: str) -> str: ...
    def set_property(self, key: str, value: str) -> bool: ...
    def get_color(self) -> str: ...
    def set_color(self, color: str) -> bool: ...
    def clear_color(self) -> bool: ...
    def get_markers(self) -> dict[int, Mapping[str, Any]]: ...
    def add_marker(
        self,
        frame: int,
        color: str,
        name: str,
        note: str,
        duration: int,
        custom_data: str,
    ) -> bool: ...
    def delete_marker_by_custom_data(self, custom_data: str) -> bool: ...
    def get_metadata(self, key: str) -> str: ...
    def set_metadata(self, key: str, value: str) -> bool: ...


@dataclass
class LivePoolClip:
    """Adapter over a Resolve ``MediaPoolItem`` (Scripting API)."""

    name: str
    _item: Any

    def get_property(self, key: str) -> str:
        return str(self._item.GetClipProperty(key) or "")

    def set_property(self, key: str, value: str) -> bool:
        return bool(self._item.SetClipProperty(key, value))

    def get_color(self) -> str:
        getter = getattr(self._item, "GetClipColor", None)
        if getter is None:
            return str(self._item.GetClipProperty("Clip Color") or "")
        return str(getter() or "")

    def set_color(self, color: str) -> bool:
        return bool(self._item.SetClipColor(color))

    def clear_color(self) -> bool:
        return bool(self._item.ClearClipColor())

    def get_markers(self) -> dict[int, Mapping[str, Any]]:
        return dict(self._item.GetMarkers() or {})

    def add_marker(
        self,
        frame: int,
        color: str,
        name: str,
        note: str,
        duration: int,
        custom_data: str,
    ) -> bool:
        return bool(self._item.AddMarker(frame, color, name, note, duration, custom_data))

    def delete_marker_by_custom_data(self, custom_data: str) -> bool:
        return bool(self._item.DeleteMarkerByCustomData(custom_data))

    def get_metadata(self, key: str) -> str:
        return str(self._item.GetMetadata(key) or "")

    def set_metadata(self, key: str, value: str) -> bool:
        return bool(self._item.SetMetadata(key, value))


@dataclass
class PoolSession:
    """Clips by name + project-level guard/switch helpers."""

    clips: dict[str, PoolClipHandle]
    project: Any | None = None

    # ---- guards & mode switch -------------------------------------------
    def assert_guard(self) -> None:
        if self.project is None:
            return  # mock session: tests own the guard
        settings = self.project.GetSettings() or {}
        science = str(settings.get("colorScienceMode", ""))
        auto = str(settings.get("isAutoColorManage", "0"))
        if science != GUARDED_COLOR_SCIENCE or auto != "0":
            raise PoolWriteGuardError(POOL_WRITE_GUARD_ERROR)

    def _separate_mode(self) -> str | None:
        if self.project is None:
            return None
        return str(self.project.GetSetting(SEPARATE_MODE_SETTING))

    def _set_separate_mode(self, value: str) -> bool:
        if self.project is None:
            return True
        return bool(self.project.SetSetting(SEPARATE_MODE_SETTING, value))

    # ---- factory ----------------------------------------------------------
    @classmethod
    def connect(cls) -> PoolSession:
        resolve = bridge.connect()
        project = resolve.GetProjectManager().GetCurrentProject()
        clips: dict[str, PoolClipHandle] = {}
        for item in _walk_pool(project):
            handle = LivePoolClip(str(item.GetName()), item)
            clips[handle.name] = handle
        return cls(clips=clips, project=project)


def _walk_pool(project: Any) -> list[Any]:
    root = project.GetMediaPool().GetRootFolder()
    out: list[Any] = []

    def walk(folder: Any) -> None:
        clips = folder.GetClips() or {}
        values = clips.values() if isinstance(clips, dict) else clips
        for item in values:
            if hasattr(item, "GetClipProperty"):
                out.append(item)
        subs = folder.GetSubFolders() or {}
        sub_values = subs.values() if isinstance(subs, dict) else subs
        for sub in sub_values:
            walk(sub)

    walk(root)
    return out


@dataclass
class LedgerRow:
    clip: str
    op: str
    before: str
    after: str
    ok: bool
    detail: str = ""

    def as_dict(self) -> dict[str, str | bool]:
        return {
            "clip": self.clip,
            "op": self.op,
            "before": self.before,
            "after": self.after,
            "ok": self.ok,
            "detail": self.detail,
        }


@dataclass
class PoolWritePlan:
    ops: list[PoolOp] = field(default_factory=list)
    skips: list[str] = field(default_factory=list)  # human-readable skip reasons
    blockers: list[str] = field(default_factory=list)

    @property
    def has_ics_ops(self) -> bool:
        return any(isinstance(op, OpSetInputColorSpace) for op in self.ops)


@dataclass
class ExecutionReport:
    applied: bool
    ledger: list[LedgerRow] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    guard_error: str | None = None

    @property
    def ok(self) -> bool:
        return self.guard_error is None and not self.errors

    @property
    def has_writes(self) -> bool:
        """True when at least one op really executed — its ledger must persist
        even if other ops failed (partial success / mode-restore refusal)."""
        return self.applied and any(row.ok for row in self.ledger)

    def summary(self) -> str:
        done = sum(1 for row in self.ledger if row.ok)
        mode = "записано" if self.applied else "dry-run"
        return f"{mode}: ops={done}/{len(self.ledger)}, ошибок={len(self.errors)}"

    def ledger_dicts(self) -> list[dict[str, str | bool]]:
        return [row.as_dict() for row in self.ledger]


def build_plan(ops: Iterable[PoolOp], skips: Sequence[str] = ()) -> PoolWritePlan:
    plan = PoolWritePlan(ops=list(ops), skips=list(skips))
    return plan


# ---- execution -----------------------------------------------------------


def _apply_op(session: PoolSession, op: PoolOp, ledger: list[LedgerRow], errors: list[str]) -> None:
    clip = session.clips.get(op.clip)
    if clip is None:
        errors.append(f"{op.clip}: клип не найден в медиапуле")
        return
    try:
        if isinstance(op, OpSetColor):
            before = clip.get_color()
            ok = clip.set_color(op.color)
            ledger.append(LedgerRow(op.clip, "set_color", before, op.color, ok))
        elif isinstance(op, OpClearColor):
            before = clip.get_color()
            ok = clip.clear_color()
            ledger.append(LedgerRow(op.clip, "clear_color", before, "", ok))
        elif isinstance(op, OpAddMarker):
            ok = clip.add_marker(op.frame, op.color, op.name, op.note, op.duration, op.custom_data)
            ledger.append(LedgerRow(op.clip, "add_marker", "", op.custom_data, ok, f"frame={op.frame}"))
        elif isinstance(op, OpDeleteMarker):
            ok = clip.delete_marker_by_custom_data(op.custom_data)
            ledger.append(LedgerRow(op.clip, "delete_marker", op.custom_data, "", ok))
        elif isinstance(op, OpSetMetadata):
            before = clip.get_metadata(op.key)
            ok = clip.set_metadata(op.key, op.value)
            ledger.append(LedgerRow(op.clip, f"metadata:{op.key}", before, op.value, ok))
        elif isinstance(op, OpSetInputColorSpace):
            before = clip.get_property(ICS_PROPERTY)
            ok = clip.set_property(ICS_PROPERTY, op.value)
            ledger.append(LedgerRow(op.clip, "input_color_space", before, op.value, ok))
        else:  # pragma: no cover - exhaustive
            errors.append(f"неизвестная операция: {op!r}")
            return
        if not ok:
            errors.append(f"{op.clip}: Resolve отклонил операцию {type(op).__name__}")
    except Exception as exc:  # noqa: BLE001 - transport faults must not kill batch
        errors.append(f"{op.clip}: {exc}")


def _is_cancelled(cancel_event: Event | None) -> bool:
    return cancel_event is not None and cancel_event.is_set()


def execute_plan(
    session: PoolSession, plan: PoolWritePlan, *, apply: bool, cancel_event: Event | None = None
) -> ExecutionReport:
    """Dry-run (apply=False) or execute with ledger; ICS ops use mode-switch."""
    if plan.blockers:
        return ExecutionReport(applied=False, errors=list(plan.blockers))
    if not apply:
        ledger = [
            LedgerRow(
                op.clip,
                type(op).__name__,
                "",
                getattr(op, "value", "") or getattr(op, "color", "") or getattr(op, "custom_data", ""),
                True,
                "dry-run",
            )
            for op in plan.ops
        ]
        return ExecutionReport(applied=False, ledger=ledger)

    report = ExecutionReport(applied=True)
    try:
        session.assert_guard()
    except PoolWriteGuardError as exc:
        return ExecutionReport(applied=False, guard_error=str(exc))

    plain = [op for op in plan.ops if not isinstance(op, OpSetInputColorSpace)]
    pair_ics = [
        op for op in plan.ops if isinstance(op, OpSetInputColorSpace) and _is_combined_value(op.value)
    ]
    hybrid_ics = [
        op for op in plan.ops if isinstance(op, OpSetInputColorSpace) and not _is_combined_value(op.value)
    ]
    cancelled = False
    for op in plain:
        if _is_cancelled(cancel_event):
            cancelled = True
            break
        _apply_op(session, op, report.ledger, report.errors)

    original = session._separate_mode()
    if pair_ics and not cancelled:
        switched = False
        try:
            if original == "1":
                switched = session._set_separate_mode("0")
                if not switched:
                    report.errors.append("не удалось переключить separateColorSpaceAndGamma")
            if original != "1" or switched:
                for ics_op in pair_ics:
                    if _is_cancelled(cancel_event):
                        cancelled = True
                        break
                    _apply_op(session, ics_op, report.ledger, report.errors)
        finally:
            if original == "1" and switched:
                restored = session._set_separate_mode("1")
                if not restored:
                    report.guard_error = (
                        "ВНИМАНИЕ: separateColorSpaceAndGamma остался в режиме 0 — "
                        "верните вручную в Project Settings."
                    )
    if hybrid_ics and not cancelled:
        # Hybrid (gamut-only) ICS writes are accepted only in separate
        # mode; Resolve normalizes the readback to the pair name and
        # leaves Input Gamma untouched.
        switched = False
        try:
            if original == "0":
                switched = session._set_separate_mode("1")
                if not switched:
                    report.errors.append("не удалось включить separateColorSpaceAndGamma")
            if original != "0" or switched:
                for ics_op in hybrid_ics:
                    if _is_cancelled(cancel_event):
                        cancelled = True
                        break
                    before = (
                        session.clips[ics_op.clip].get_property(ICS_PROPERTY)
                        if ics_op.clip in session.clips
                        else ""
                    )
                    if not _apply_hybrid_ics(session, ics_op, report.ledger, before):
                        report.errors.append(
                            f"{ics_op.clip}: Resolve отклонил гибридную запись ICS {ics_op.value!r}"
                        )
        finally:
            if original == "0" and switched:
                restored = session._set_separate_mode("0")
                if not restored:
                    report.guard_error = (
                        "ВНИМАНИЕ: separateColorSpaceAndGamma остался в режиме 1 — "
                        "верните вручную в Project Settings."
                    )
    if cancelled:
        report.errors.append("запись прервана пользователем")
    return report


def _apply_hybrid_ics(
    session: PoolSession, op: OpSetInputColorSpace, ledger: list[LedgerRow], before: str
) -> bool:
    """Write a bare-gamut ICS in separate mode; returns whether Resolve took it."""
    clip = session.clips.get(op.clip)
    if clip is None:
        return False
    try:
        ok = clip.set_property(ICS_PROPERTY, op.value)
        ledger.append(
            LedgerRow(op.clip, "input_color_space", before, op.value, ok, "hybrid: separate-mode write")
        )
        return bool(ok)
    except Exception as exc:  # noqa: BLE001 - transport faults must not kill batch
        ledger.append(LedgerRow(op.clip, "input_color_space", before, op.value, False, f"hybrid: {exc}"))
        return False


def _write_ics_with_mode(
    session: PoolSession, clip: PoolClipHandle, value: str, *, combined: bool
) -> tuple[bool, str | None, bool]:
    """Write an ICS value under its protocol mode, restoring the project's.

    Returns ``(ok, guard_error, switch_failed)``. The protocol follows the
    *value shape* (pair/preset -> combined, bare gamut -> separate), not the
    project's current mode: writing a bare "before" value in combined mode
    is rejected by Resolve (live, separate-mode project, 2026-12-12 — the
    old revert always switched to combined and silently failed there).
    A mock session (``project is None``) gets a plain write, as before.
    """
    original = session._separate_mode()
    wanted = "0" if combined else "1"
    switched = False
    guard_error: str | None = None
    ok = False
    switch_failed = False
    try:
        if original is not None and original != wanted:
            switched = session._set_separate_mode(wanted)
            if not switched:
                switch_failed = True
        if not switch_failed:
            ok = bool(clip.set_property(ICS_PROPERTY, value))
    finally:
        if switched and original is not None and not session._set_separate_mode(original):
            guard_error = (
                f"ВНИМАНИЕ: separateColorSpaceAndGamma остался в режиме {wanted} — "
                "верните вручную в Project Settings."
            )
    return ok, guard_error, switch_failed


# ---- revert --------------------------------------------------------------


def revert_ledger(
    session: PoolSession, ledger: Iterable[Mapping[str, Any]], *, cancel_event: Event | None = None
) -> ExecutionReport:
    """Best-effort undo of an executed ledger (reverse order)."""
    try:
        session.assert_guard()
    except PoolWriteGuardError as exc:
        return ExecutionReport(applied=False, guard_error=str(exc))
    report = ExecutionReport(applied=True)
    rows = [row for row in ledger if row.get("ok")]
    for row in reversed(rows):
        if _is_cancelled(cancel_event):
            report.errors.append("откат прерван пользователем")
            break
        clip = session.clips.get(str(row["clip"]))
        if clip is None:
            report.errors.append(f"{row['clip']}: клип недоступен для отката")
            continue
        op = str(row["op"])
        before = str(row["before"])
        try:
            if op in ("set_color", "clear_color"):
                ok = clip.set_color(before) if before else clip.clear_color()
            elif op == "add_marker":
                ok = clip.delete_marker_by_custom_data(str(row["after"]))
            elif op == "delete_marker":
                ok = True  # cannot resurrect deleted markers without full info
                report.errors.append(f"{row['clip']}: удалённый маркер не восстанавливается")
            elif op.startswith("metadata:"):
                key = op.split(":", 1)[1]
                ok = clip.set_metadata(key, before)
            elif op == "input_color_space":
                if before == PROJECT_ICS:
                    report.errors.append(
                        f"{row['clip']}: исходное значение «Project» вернуть нельзя — "
                        "Resolve не принимает запись «Project» (проверено 2026-12-08); "
                        "верните вручную: клип должен снова наследовать настройки проекта"
                    )
                    report.ledger.append(
                        LedgerRow(
                            str(row["clip"]),
                            f"revert:{op}",
                            str(row["after"]),
                            before,
                            False,
                            detail="Project не пишется через API",
                        )
                    )
                    continue
                # Protocol follows the before-value shape: pair/preset writes
                # run in combined mode, bare gamuts in separate mode (the old
                # always-combined revert was rejected for bare befores in
                # separate-mode projects — live, 2026-12-12).
                ok, guard_error, switch_failed = _write_ics_with_mode(
                    session, clip, before, combined=_is_combined_value(before)
                )
                if guard_error is not None:
                    report.guard_error = guard_error
                if switch_failed:
                    report.errors.append(
                        f"{row['clip']}: откат ICS не выполнен — переключение режима не удалось"
                    )
                elif not ok and not before:
                    report.errors.append(f"{row['clip']}: откат ICS в пустое значение не подтверждён API")
                elif not ok:
                    report.errors.append(f"{row['clip']}: откат ICS не выполнен — запись не удалась")
            else:
                ok = False
                report.errors.append(f"{row['clip']}: неизвестная операция отката {op}")
            report.ledger.append(LedgerRow(str(row["clip"]), f"revert:{op}", str(row["after"]), before, ok))
        except Exception as exc:  # noqa: BLE001
            report.errors.append(f"{row['clip']}: {exc}")
    return report
