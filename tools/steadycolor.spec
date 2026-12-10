# -*- mode: python -*-
# PyInstaller spec for SteadyColor for DaVinci Resolve (macOS .app, onedir).
#
# Build (from repo root):
#   .venv/bin/python -m PyInstaller tools/steadycolor.spec --clean --noconfirm
# Output:
#   dist/SteadyColor.app
#
# Resolve provides DaVinciResolveScript at runtime — it is excluded here and
# located via RESOLVE_SCRIPT_API/RESOLVE_SCRIPT_LIB at start (see bridge.py).

from __future__ import annotations

import os
import re

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(SPEC)))
_VERSION = re.search(
    r"__version__\s*=\s*[\"'](.+?)[\"']", open(f"{_ROOT}/src/steadycolor/app/version.py").read()
).group(1)

a = Analysis(
    ["steadycolor_app.py"],
    pathex=[os.path.join(_ROOT, "src")],
    binaries=[],
    datas=[(os.path.join(_ROOT, "src", "steadycolor", "resources", "AppIcon.icns"), "resources")],
    hiddenimports=[
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
        "steadycolor",
        "steadycolor.app",
        "steadycolor.app.window",
        "steadycolor.app.theme",
        "steadycolor.app.settings",
        "steadycolor.app.workers",
        "steadycolor.app.service",
        "steadycolor.bridge",
        "steadycolor.pool_write",
        "steadycolor.plan",
        "steadycolor.mapping",
        "steadycolor.cli",
        "steadycolor.compat",
        "steadycolor.detect",
        "steadycolor.detect.registry",
        "steadycolor.detect.sony_scan",
        "steadycolor.detect.panasonic",
        "steadycolor.detect.dji",
        "steadycolor.detect.bmd",
        "steadycolor.detect.qtmeta",
        "steadycolor.detect.boxes",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "DaVinciResolveScript",  # provided by Resolve at runtime
        "numpy",
        "scipy",
        "matplotlib",
        "cv2",
        "PIL",
        "pytest",
        "ruff",
        "mypy",
    ],
    cipher=None,
    noarchive=False,
)

pyz = PYZ(a.pure, cipher=None)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="SteadyColor",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    name="SteadyColor",
)

app = BUNDLE(
    coll,
    name="SteadyColor.app",
    icon=os.path.join(_ROOT, "src", "steadycolor", "resources", "AppIcon.icns"),
    bundle_identifier="com.steadycolor.resolve",
    info_plist={
        "CFBundleName": "SteadyColor",
        "CFBundleDisplayName": "SteadyColor for Resolve",
        "CFBundleVersion": _VERSION,
        "CFBundleShortVersionString": _VERSION,
        "NSHighResolutionCapable": True,
    },
)
