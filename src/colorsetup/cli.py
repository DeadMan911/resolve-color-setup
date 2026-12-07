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
from .mapping import map_detection
from .plan import AutocolorRow, build_autocolor_plan
from .pool_write import (
    ExecutionReport,
    PoolSession,
    execute_plan,
    revert_ledger,
)

__all__ = ["LedgerStore", "main", "scan_folder", "preview", "apply", "undo"]

_VIDEO_SUFFIXES = frozenset({".mp4", ".mov", ".mxf", ".braw", ".mxs"})


@dataclass
class LedgerStore:
    directory: Path

    def save(self, rows: Sequence[dict]) -> Path:
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / "pool_write_ledger.json"
        path.write_text(json.dumps({"rows": list(rows)}, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def load(self) -> list[dict]:
        path = self.directory / "pool_write_ledger.json"
        if not path.exists():
            return []
        return list(json.loads(path.read_text(encoding="utf-8")).get("rows", []))


def default_ledger_dir() -> Path:
    return Path.home() / ".colorsetup" / "ledger"


def _clip_paths(session: PoolSession) -> dict[str, str]:
    out: dict[str, str] = {}
    for name, clip in session.clips.items():
        getter = getattr(clip, "get_property", None)
        path = getter("File Path") if getter else ""
        out[name] = str(path or "")
    return out


def scan_folder(paths: Sequence[Path]) -> list[AutocolorRow]:
    rows: list[AutocolorRow] = []
    for p in paths:
        files = [p] if p.is_file() else sorted(q for q in p.rglob("*") if q.suffix.lower() in _VIDEO_SUFFIXES)
        for f in files:
            det = detect_mod.detect(f)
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
) -> tuple[list[AutocolorRow], list[str]]:
    plan, rows = build_autocolor_plan(session.clips, _clip_paths(session), only_empty=only_empty)
    return rows, plan.skips


def apply(
    session: PoolSession,
    *,
    only_empty: bool = True,
    ledger: LedgerStore | None = None,
) -> tuple[ExecutionReport, list[AutocolorRow]]:
    plan, rows = build_autocolor_plan(session.clips, _clip_paths(session), only_empty=only_empty)
    report = execute_plan(session, plan, apply=True)
    if report.ok and report.ledger and ledger is not None:
        ledger.save(report.ledger_dicts())
    return report, rows


def undo(session: PoolSession, ledger: LedgerStore) -> ExecutionReport:
    rows = ledger.load()
    if not rows:
        return ExecutionReport(applied=False, errors=["журнал записей пуст"])
    return revert_ledger(session, rows)


def _print_rows(rows: Sequence[AutocolorRow]) -> None:
    for r in rows:
        if r.planned:
            print(f"{r.clip}: {r.current or '(пусто)'} -> {r.planned} [{r.vendor} {r.detected_gamma}]")
        else:
            print(f"{r.clip}: пропуск — {r.skip_reason}")


def main(
    argv: Sequence[str] | None = None,
    *,
    session_factory: Callable[[], PoolSession] | None = None,
) -> int:
    parser = argparse.ArgumentParser(
        prog="colorsetup", description="Input Color Space assignment for Resolve"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_scan = sub.add_parser("scan", help="детект профилей по папке/файлам без Resolve")
    p_scan.add_argument("paths", nargs="+", type=Path)
    p_prev = sub.add_parser("preview", help="dry-run по медиапулу открытого проекта")
    p_prev.add_argument("--all", action="store_true", help="не только пустые поля")
    p_apply = sub.add_parser("apply", help="записать ICS в медиапул (с журналом)")
    p_apply.add_argument("--all", action="store_true")
    sub.add_parser("undo", help="откат последней записи по журналу")
    args = parser.parse_args(argv)

    if args.cmd == "scan":
        _print_rows(scan_folder(args.paths))
        return 0

    factory = session_factory or PoolSession.connect
    try:
        session = factory()
    except Exception as exc:  # noqa: BLE001
        print(f"Ошибка подключения: {exc}", file=sys.stderr)
        return 2

    if args.cmd == "preview":
        rows, _skips = preview(session, only_empty=not args.all)
        _print_rows(rows)
        return 0
    if args.cmd == "apply":
        report, rows = apply(session, only_empty=not args.all, ledger=LedgerStore(default_ledger_dir()))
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
