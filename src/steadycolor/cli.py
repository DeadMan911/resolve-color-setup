"""CLI: scan / preview / apply / undo without a GUI.

Dry-run is the default everywhere; ``apply`` requires an explicit flag and
stores a JSON ledger next to the user data dir for ``undo``.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from . import detect as detect_mod
from .detect.registry import FAMILIES, FamilyStatus
from .mapping import map_detection
from .plan import VIDEO_SUFFIXES, AutocolorRow, build_autocolor_plan, video_clips
from .pool_write import (
    ExecutionReport,
    PoolSession,
    execute_plan,
    revert_ledger,
)

__all__ = ["LedgerStore", "main", "scan_folder", "preview", "apply", "undo"]


@dataclass
class LedgerStore:
    directory: Path

    def save(self, rows: Sequence[dict]) -> Path:
        """Persist ledger rows, merging with any previous run's rows.

        A later apply must not erase the undo trail of earlier writes
        (live failure 2026-12-12: a second run overwrote the file with only
        its own rows, leaving clips from the first run un-revertible). Per
        (clip, op) the *earliest* ``before`` wins — undo returns to the
        state before this tool first touched the clip — while ``after``
        follows the latest successful write. A corrupt existing ledger is
        replaced (undo reports corruption on load; save stays best-effort).
        """
        try:
            existing = self.load()
        except (OSError, ValueError, AttributeError):
            existing = []
        merged: dict[tuple[str, str], dict] = {}
        order: list[tuple[str, str]] = []
        for row in [*existing, *rows]:
            key = (str(row.get("clip", "")), str(row.get("op", "")))
            if key not in merged:
                merged[key] = dict(row)
                order.append(key)
                continue
            prev = merged[key]
            if row.get("ok"):
                prev["after"] = row.get("after", prev.get("after", ""))
                prev["detail"] = row.get("detail", prev.get("detail", ""))
            prev["ok"] = bool(prev.get("ok")) or bool(row.get("ok"))
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / "pool_write_ledger.json"
        merged_rows = [merged[key] for key in order]
        path.write_text(json.dumps({"rows": merged_rows}, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def load(self) -> list[dict]:
        path = self.directory / "pool_write_ledger.json"
        if not path.exists():
            return []
        return list(json.loads(path.read_text(encoding="utf-8")).get("rows", []))


def default_ledger_dir() -> Path:
    return Path.home() / ".steadycolor" / "ledger"


def _clip_paths(session: PoolSession) -> dict[str, str]:
    out: dict[str, str] = {}
    for name, clip in session.clips.items():
        getter = getattr(clip, "get_property", None)
        path = getter("File Path") if getter else ""
        out[name] = str(path or "")
    return out


def scan_folder(
    paths: Sequence[Path],
    *,
    enabled_families: frozenset[str] | None = None,
) -> list[AutocolorRow]:
    """Detect capture profiles under paths (no Resolve needed)."""
    rows: list[AutocolorRow] = []
    for p in paths:
        files = [p] if p.is_file() else sorted(q for q in p.rglob("*") if q.suffix.lower() in VIDEO_SUFFIXES)
        for f in files:
            det = detect_mod.detect(f, enabled_families=enabled_families)
            res = map_detection(det)
            rows.append(
                AutocolorRow(
                    clip=f.name,
                    current="",
                    vendor=det.vendor if det.detected else None,
                    detected_gamma=det.gamma,
                    detected_primaries=det.primaries,
                    planned=res.target,
                    skip_reason=res.skip_reason,
                )
            )
    return rows


def preview(
    session: PoolSession,
    *,
    only_empty: bool = True,
    enabled_families: frozenset[str] | None = None,
) -> tuple[list[AutocolorRow], list[str]]:
    plan, rows = build_autocolor_plan(
        video_clips(session.clips),
        _clip_paths(session),
        only_empty=only_empty,
        enabled_families=enabled_families,
    )
    return rows, plan.skips


def apply(
    session: PoolSession,
    *,
    only_empty: bool = True,
    enabled_families: frozenset[str] | None = None,
    ledger: LedgerStore | None = None,
) -> tuple[ExecutionReport, list[AutocolorRow]]:
    plan, rows = build_autocolor_plan(
        video_clips(session.clips),
        _clip_paths(session),
        only_empty=only_empty,
        enabled_families=enabled_families,
    )
    report = execute_plan(session, plan, apply=True)
    if report.has_writes and ledger is not None:
        ledger.save(report.ledger_dicts())
    return report, rows


def undo(session: PoolSession, ledger: LedgerStore) -> ExecutionReport:
    try:
        rows = ledger.load()
    except (OSError, ValueError, AttributeError) as exc:
        return ExecutionReport(applied=False, errors=[f"журнал записей повреждён: {exc}"])
    if not rows:
        return ExecutionReport(applied=False, errors=["журнал записей пуст"])
    return revert_ledger(session, rows)


def _print_rows(rows: Sequence[AutocolorRow]) -> None:
    for r in rows:
        if r.planned:
            print(f"{r.clip}: {r.current or '(пусто)'} -> {r.planned} [{r.vendor} {r.detected_gamma}]")
        else:
            print(f"{r.clip}: пропуск — {r.skip_reason}")


def _add_families(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--families",
        default=None,
        help="семейства для поиска профилей, через запятую (например sony,bmd); по умолчанию все готовые",
    )


def _parse_families(spec: str) -> frozenset[str]:
    """Parse ``--families``; warn and drop unknown or not-yet-shipped ids."""
    ids = frozenset(part.strip() for part in spec.split(",") if part.strip())
    ready = {fid for fid, info in FAMILIES.items() if info.status is FamilyStatus.READY}
    for fid in sorted(ids - set(FAMILIES)):
        print(f"ПРЕДУПРЕЖДЕНИЕ: неизвестное семейство «{fid}»", file=sys.stderr)
    for fid in sorted(ids & (set(FAMILIES) - ready)):
        print(
            f"ПРЕДУПРЕЖДЕНИЕ: «{fid}» ещё без детектора (ждёт живой образец) — пропущено",
            file=sys.stderr,
        )
    return ids & ready


def main(
    argv: Sequence[str] | None = None,
    *,
    session_factory: Callable[[], PoolSession] | None = None,
) -> int:
    parser = argparse.ArgumentParser(
        prog="steadycolor", description="Input Color Space assignment for Resolve"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_scan = sub.add_parser("scan", help="детект профилей по папке/файлам без Resolve")
    p_scan.add_argument("paths", nargs="+", type=Path)
    _add_families(p_scan)
    p_prev = sub.add_parser("preview", help="dry-run по медиапулу открытого проекта")
    p_prev.add_argument("--all", action="store_true", help="не только пустые поля")
    _add_families(p_prev)
    p_apply = sub.add_parser("apply", help="записать ICS в медиапул (с журналом)")
    p_apply.add_argument("--all", action="store_true")
    _add_families(p_apply)
    sub.add_parser("undo", help="откат последней записи по журналу")
    args = parser.parse_args(argv)

    if args.cmd == "scan":
        families = None if args.families is None else _parse_families(args.families)
        _print_rows(scan_folder(args.paths, enabled_families=families))
        return 0

    factory = session_factory or PoolSession.connect
    try:
        session = factory()
    except Exception as exc:  # noqa: BLE001
        print(f"Ошибка подключения: {exc}", file=sys.stderr)
        return 2

    if args.cmd == "preview":
        families = None if args.families is None else _parse_families(args.families)
        rows, _skips = preview(session, only_empty=not args.all, enabled_families=families)
        _print_rows(rows)
        return 0
    if args.cmd == "apply":
        families = None if args.families is None else _parse_families(args.families)
        report, rows = apply(
            session,
            only_empty=not args.all,
            enabled_families=families,
            ledger=LedgerStore(default_ledger_dir()),
        )
        _print_rows(rows)
        print(report.summary())
        for err in report.errors:
            print(f"ОШИБКА: {err}", file=sys.stderr)
        if report.guard_error:
            print(f"GUARD: {report.guard_error}", file=sys.stderr)
        return 0 if report.ok else 1
    if args.cmd == "undo":
        report = undo(session, LedgerStore(default_ledger_dir()))
        print(report.summary())
        for err in report.errors:
            print(f"ОШИБКА: {err}", file=sys.stderr)
        return 0 if report.ok else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
