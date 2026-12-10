#!/usr/bin/env python3
"""Package the built .app into a DMG with a bilingual (RU/EN) install guide.

Staging happens in /tmp (the repo volume may not support hdiutil), the finished
``SteadyColor.app.dmg`` lands in ``tools/builds/v<version>/`` next to the .app,
the zip and ``SHA256SUMS.txt`` (recomputed for zip + dmg).

Prerequisite: ``tools/build_app.py`` has produced ``SteadyColor.app``.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "tools" / "dmg_install_guide.html"


def version() -> str:
    text = (ROOT / "src" / "steadycolor" / "app" / "version.py").read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.startswith("__version__"):
            return line.split("=")[1].strip().strip('"').strip("'")
    raise RuntimeError("version not found")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    ver = version()
    builds = ROOT / "tools" / "builds" / f"v{ver}"
    app = builds / "SteadyColor.app"
    if not app.is_dir():
        print(f"нет сборки: {app} — сначала tools/build_app.py", file=sys.stderr)
        return 1
    dmg_out = builds / "SteadyColor.app.dmg"
    zip_out = builds / "SteadyColor.app.zip"

    stage = Path(tempfile.mkdtemp(prefix=f"steadycolor-dmg-{ver}-"))
    try:
        shutil.copytree(app, stage / "SteadyColor.app", symlinks=True)
        (stage / "Applications").symlink_to("/Applications")
        html = GUIDE.read_text(encoding="utf-8").replace("{version}", ver)
        (stage / "УСТАНОВКА-INSTALL.html").write_text(html, encoding="utf-8")
        dmg_tmp = Path(tempfile.mkdtemp(prefix="steadycolor-dmg-out-")) / "out.dmg"
        subprocess.run(
            [
                "hdiutil",
                "create",
                "-volname",
                f"SteadyColor for Resolve {ver}",
                "-srcfolder",
                str(stage),
                "-ov",
                "-format",
                "UDZO",
                "-quiet",
                str(dmg_tmp),
            ],
            check=True,
        )
        shutil.move(dmg_tmp, dmg_out)
    finally:
        shutil.rmtree(stage, ignore_errors=True)

    # refresh the zip and the checksums so all artifacts match the same app
    if zip_out.exists():
        zip_out.unlink()
    subprocess.run(["ditto", "-c", "-k", "--keepParent", str(app), str(zip_out)], check=True)
    lines = [f"{sha256(zip_out)}  SteadyColor.app.zip", f"{sha256(dmg_out)}  SteadyColor.app.dmg"]
    (builds / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"готово: {dmg_out}")
    print(f"хэши: {builds / 'SHA256SUMS.txt'}")
    return 0


if __name__ == "__main__":
    import sys

    raise SystemExit(main())
