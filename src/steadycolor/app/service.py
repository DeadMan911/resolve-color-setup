"""GUI-facing pool operations: scan (dry-run) and write (with ledger).

Thin layer over :mod:`steadycolor.plan` / :mod:`steadycolor.pool_write` so the
window and the tests share exactly one code path.  No Qt here.
"""

from __future__ import annotations

from collections.abc import Mapping
from threading import Event

from ..plan import AutocolorRow, build_autocolor_plan
from ..plan import video_clips as plan_video_clips
from ..pool_write import ExecutionReport, PoolClipHandle, PoolSession, execute_plan

__all__ = ["clip_paths", "scan_pool", "video_clips", "write_pool"]


def video_clips(session: PoolSession) -> dict[str, PoolClipHandle]:
    """Video-media pool clips only (delegate to the planner filter)."""
    return plan_video_clips(session.clips)


def clip_paths(session: PoolSession) -> dict[str, str]:
    out: dict[str, str] = {}
    for name, clip in session.clips.items():
        path = clip.get_property("File Path")
        out[name] = str(path or "")
    return out


def scan_pool(
    session: PoolSession,
    *,
    only_empty: bool = True,
    enabled_families: frozenset[str] | None = None,
    cancel_event: Event | None = None,
) -> list[AutocolorRow]:
    """Build the dry-run preview rows without touching Resolve (video only)."""
    _plan, rows = build_autocolor_plan(
        plan_video_clips(session.clips),
        clip_paths(session),
        only_empty=only_empty,
        enabled_families=enabled_families,
        cancel_event=cancel_event,
    )
    return rows


def write_pool(
    session: PoolSession,
    *,
    only_empty: bool = True,
    enabled_families: frozenset[str] | None = None,
    apply: bool,
    cancel_event: Event | None = None,
) -> tuple[ExecutionReport, list[AutocolorRow]]:
    """Dry-run (``apply=False``) or execute the plan; rows reflect the plan."""
    plan, rows = build_autocolor_plan(
        plan_video_clips(session.clips),
        clip_paths(session),
        only_empty=only_empty,
        enabled_families=enabled_families,
        cancel_event=cancel_event,
    )
    report = execute_plan(session, plan, apply=apply, cancel_event=cancel_event)
    return report, rows


def rows_by_clip(rows: list[AutocolorRow]) -> Mapping[str, AutocolorRow]:
    return {row.clip: row for row in rows}
