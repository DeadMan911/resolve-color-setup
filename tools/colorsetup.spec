# -*- mode: python -*-
# PyInstaller spec for ColorSetup for DaVinci Resolve (macOS .app, onedir).
#
# Build (from repo root):
#   .venv/bin/python -m PyInstaller tools/colorsetup.spec --clean --noconfirm
# Output:
#   dist/ColorSetup.app
#
# Resolve provides DaVinciResolveScript at runtime — it is excluded here and
# located via RESOLVE_SCRIPT_API/RESOLVE_SCRIPT_LIB at start (see bridge.py).

from __future__ import annotations

import os
import re

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(SPEC)))
_VERSION = re.search(
    r"__version__\s*=\s*[\"'](.+?)[\"']", open(f"{_ROOT}/src/colorsetup/app/version.py").read()
).group(1)

a = Analysis(
    ["colorsetup_app.py"],
    pathex=["../src"],
    binaries=[],
    datas=[("../src/colorsetup/resources/AppIcon.icns", "resources")],
    hiddenimports=[
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
        "colorsetup",
        "colorsetup.app",
        "colorsetup.app.window",
        "colorsetup.app.theme",
        "colorsetup.app.settings",
        "colorsetup.app.workers",
        "colorsetup.app.service",
        "colorsetup.bridge",
        "colorsetup.pool_write",
        "colorsetup.plan",
        "colorsetup.mapping",
        "colorsetup.cli",
        "colorsetup.compat",
        "colorsetup.detect",
        "colorsetup.detect.registry",
        "colorsetup.detect.sony_scan",
        "colorsetup.detect.panasonic",
        "colorsetup.detect.dji",
        "colorsetup.detect.bmd",
        "colorsetup.detect.qtmeta",
        "colorsetup.detect.boxes",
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
    name="ColorSetup",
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
    name="ColorSetup",
)

app = BUNDLE(
    coll,
    name="ColorSetup.app",
    icon="../src/colorsetup/resources/AppIcon.icns",
    bundle_identifier="com.colorsetup.resolve",
    info_plist={
        "CFBundleName": "ColorSetup",
        "CFBundleDisplayName": "ColorSetup for Resolve",
        "CFBundleVersion": _VERSION,
        "CFBundleShortVersionString": _VERSION,
        "NSHighResolutionCapable": True,
    },
)
