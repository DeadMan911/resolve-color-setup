"""Sync vendored core files from the canonical gimbal-stability repo.

Usage:
    python tools/sync_core.py [--src /path/to/gimbal-stability] [--check]

Copies ``resolve_pool_write.py`` and ``sony_nrt.py`` into this project with a
provenance header (source commit), or with ``--check`` only reports whether the
bodies drifted (exit 1 on drift/missing source, 2 on unusable source).  Divergences must be recorded in
docs/ARCHITECTURE.md §6.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

TARGETS: dict[str, str] = {
    "src/gimbal_stability/resolve_pool_write.py": "src/steadycolor/pool_write.py",
    "src/gimbal_stability/sony_nrt.py": "src/steadycolor/detect/sony_scan.py",
}
_PROV_RE = re.compile(r"^Vendored from gimbal-stability commit ([0-9a-f]+)", re.MULTILINE)


def _head_commit(src: Path) -> str:
    out = subprocess.run(
        ["git", "-C", str(src), "rev-parse", "--short", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    )
    return out.stdout.strip()


def _body(text: str) -> str:
    """Strip module docstring so headers do not count as drift."""
    if not text.startswith('"""'):
        return text
    end = text.find('"""', 3)
    return text[end + 3 :] if end != -1 else text


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, default=ROOT.parent / "gimbal-stability")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    src_root: Path = args.src
    if not (src_root / "src" / "gimbal_stability").exists():
        print(f"источник не найден: {src_root}", file=sys.stderr)
        return 2
    try:
        commit = _head_commit(src_root)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"источник не является git-репозиторием: {src_root} ({exc})", file=sys.stderr)
        return 2
    drift = 0
    for rel_src, rel_dst in TARGETS.items():
        src_path = src_root / rel_src
        if not src_path.exists():
            print(f"MISSING-SRC {rel_src} — canonical file gone (upstream refactor?)", file=sys.stderr)
            drift += 1
            continue
        src_text = src_path.read_text(encoding="utf-8")
        dst_path = ROOT / rel_dst
        if not dst_path.exists():
            print(f"MISSING {rel_dst}")
            drift += 1
            continue
        dst_text = dst_path.read_text(encoding="utf-8")
        same = _body(src_text).strip() == _body(dst_text).strip()
        prov = _PROV_RE.search(dst_text)
        if args.check:
            status = "OK" if same and prov and prov.group(1) == commit else "DRIFT"
            print(f"{status} {rel_dst} (src@{commit}, vendored@{prov.group(1) if prov else '?'})")
            if status == "DRIFT":
                drift += 1
            continue
        header = (
            f'"""Vendored from gimbal-stability commit {commit}\n'
            f"(`{rel_src}`, synced by tools/sync_core.py).\n"
            '"""\n\n'
        )
        dst_path.write_text(header + _body(src_text).lstrip("\n"), encoding="utf-8")
        print(f"SYNCED {rel_dst} <- {rel_src}@{commit}")
    return 1 if drift else 0


if __name__ == "__main__":
    raise SystemExit(main())
