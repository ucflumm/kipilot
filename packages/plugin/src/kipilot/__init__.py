"""
kipilot — KiCad plugin package
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
This file is the entry point for KiCad 8's ActionPlugin system.

KiCad 8 loads every package in the scripting/plugins/ directory by
importing it.  Placing ``plugin.register()`` here causes the action to
appear in the Tools menu and toolbar automatically.

For KiCad 9 IPC mode, see ``__main__.py``.
"""

from __future__ import annotations

import sys


def _try_import_pcbnew() -> bool:
    try:
        import pcbnew  # noqa: F401, PLC0415
        return True
    except ImportError:
        return False


# Only register the ActionPlugin when actually running inside KiCad 8.
# Outside KiCad (e.g. in tests), pcbnew is not available.
_INSIDE_KICAD = "pcbnew" in sys.modules or _try_import_pcbnew()


if _INSIDE_KICAD:
    try:
        from kipilot.action import KiPilotAction

        _plugin_instance = KiPilotAction()
        _plugin_instance.register()
    except ImportError:
        pass  # Running in IPC venv — action.py is not deployed here
