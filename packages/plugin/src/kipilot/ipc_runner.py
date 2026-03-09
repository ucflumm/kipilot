"""
KiCad 9 IPC — plugin runner
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Entry point when KiCad 9 launches the plugin as an external process.

KiCad sets:
  KICAD_API_SOCKET — path to the IPC Unix socket / named pipe
  KICAD_API_TOKEN  — unique token for this KiCad instance

Flow:
  1. Connect to KiCad via kipy.KiCad()
  2. Collect board context (footprints, nets, KiCad version)
  3. Show wx PromptDialog  (standalone wx.App — no KiCad parent)
  4. POST to backend via get_client()
  5. Show wx PreviewDialog with the result
"""

from __future__ import annotations

import sys
from typing import Any


def _collect_ipc_context() -> dict[str, Any]:
    """
    Collect board context via the KiCad 9 IPC API (kicad-python / kipy).

    Falls back to empty context if kipy is not available or KiCad is
    not running (e.g. during testing).
    """
    context: dict[str, Any] = {
        "kicad_version": "9.0.0",
        "sheet_name": None,
        "existing_refs": [],
        "existing_net_names": [],
    }

    try:
        import kipy  # noqa: PLC0415 — lazy import; only in KiCad 9 venv

        kicad = kipy.KiCad()

        # Version string
        try:
            context["kicad_version"] = kicad.get_version().version_string
        except Exception:
            pass

        # Board context
        try:
            board = kicad.get_board()

            # Existing component references
            context["existing_refs"] = sorted(
                {fp.reference_name for fp in board.get_footprints()}
            )

            # Net names
            try:
                context["existing_net_names"] = sorted(
                    {
                        net.name
                        for net in board.get_nets()
                        if net.name
                    }
                )
            except Exception:
                pass

        except Exception:
            pass

    except ImportError:
        # kipy is not installed — probably running outside KiCad 9
        pass
    except Exception:
        # KiCad is not running or socket is not available
        pass

    return context


def run() -> None:
    """Main entry point for the KiCad 9 IPC plugin."""
    import wx  # noqa: PLC0415

    from kipilot.client import CopilotClientError, get_client
    from kipilot.dialog_wx import PromptDialog
    from kipilot.preview_wx import PreviewDialog

    # Create a standalone wx.App — we are an external subprocess,
    # not running inside KiCad's own wx event loop.
    app = wx.App(False)

    # 1. Collect KiCad context
    context = _collect_ipc_context()

    # 2. Show prompt dialog (parent=None — standalone window)
    dlg = PromptDialog(parent=None)
    if dlg.ShowModal() != wx.ID_OK:
        dlg.Destroy()
        sys.exit(0)

    prompt = dlg.prompt
    backend_url = dlg.backend_url
    dlg.Destroy()

    # 3. Call backend
    client = get_client()
    try:
        result = client.request_plan(prompt, context, backend_url)
    except CopilotClientError as exc:
        wx.MessageBox(
            str(exc),
            "KiPilot — Backend Error",
            wx.OK | wx.ICON_ERROR,
        )
        sys.exit(1)
    except Exception as exc:
        wx.MessageBox(
            str(exc),
            "KiPilot — Unexpected Error",
            wx.OK | wx.ICON_ERROR,
        )
        sys.exit(1)

    # 4. Show preview (parent=None — standalone window)
    preview = PreviewDialog(parent=None, plan=result)
    preview.ShowModal()
    preview.Destroy()
