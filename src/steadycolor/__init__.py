"""SteadyColor for DaVinci Resolve — multi-vendor Input Color Space assignment.

Born 2026-12-08 as a split from gimbal-stability (SteadyTakes): colour metadata
is a multi-vendor domain (Sony/DJI/Canon/...), gyro stability is not.  Shared
write core is vendored from SteadyTakes with provenance headers.
"""

from __future__ import annotations

from .app.version import __version__

__all__ = ["__version__"]
