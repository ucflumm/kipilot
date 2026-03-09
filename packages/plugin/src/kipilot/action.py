"""
KiCad 8 — ActionPlugin entry
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Subclasses pcbnew.ActionPlugin.  KiCad 8 loads this by importing the
``kipilot`` package and calling ``register()`` (see __init__.py).

``Run()`` is invoked each time the user clicks the toolbar button.
"""

from __future__ import annotations

import os
from typing import Any

try:
    import pcbnew  # type: ignore[import-untyped]  # provided by KiCad 8
except ImportError:
    pcbnew = None  # type: ignore[assignment]  # allows importing outside KiCad

try:
    import wx  # type: ignore[import-untyped]
except ImportError:
    wx = None  # type: ignore[assignment]

from kipilot.client import CopilotClientError, get_client


def _collect_context() -> dict[str, Any]:
    """
    Collect KiCad context from the running pcbnew instance.

    Returns a dict compatible with KiCadContext in the schemas package.
    """
    context: dict[str, Any] = {
        "kicad_version": "8.0.0",  # fallback
        "sheet_name": None,
        "existing_refs": [],
        "existing_net_names": [],
    }

    if pcbnew is None:
        return context

    try:
        # Version
        context["kicad_version"] = str(pcbnew.GetBuildVersion())
    except Exception:
        pass

    try:
        board = pcbnew.GetBoard()
        if board:
            # Existing component references
            context["existing_refs"] = sorted(
                {str(fp.GetReference()) for fp in board.GetFootprints()}
            )
            # Net names (skip empty string net)
            net_info = board.GetNetInfo()
            context["existing_net_names"] = sorted(
                str(name)
                for name in net_info.NetsByName().keys()
                if name
            )
            # Title block / sheet name
            try:
                title_block = board.GetTitleBlock()
                context["sheet_name"] = str(title_block.GetTitle()) or None
            except Exception:
                pass
    except Exception:
        pass

    return context


class KiPilotAction(pcbnew.ActionPlugin if pcbnew else object):  # type: ignore[misc]
    """KiCad 8 action plugin."""

    def defaults(self) -> None:
        self.name = "KiPilot"
        self.category = "AI Tools"
        self.description = "AI-powered schematic planning assistant"
        self.show_toolbar_button = True
        self.icon_file_name = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "icon.png"
        )

    def Run(self) -> None:  # noqa: N802 — KiCad API requires PascalCase
        if wx is None:
            print("[kipilot] wx is not available — cannot show dialog")
            return

        parent = wx.GetTopLevelWindows()[0] if wx.GetTopLevelWindows() else None

        from kipilot.dialog_wx import PromptDialog
        dlg = PromptDialog(parent)

        if dlg.ShowModal() != wx.ID_OK:
            dlg.Destroy()
            return

        prompt = dlg.prompt
        backend_url = dlg.backend_url
        dlg.Destroy()

        # Show a progress cursor while waiting for the backend
        wx.BeginBusyCursor()
        try:
            client = get_client()
            context = _collect_context()
            result = client.request_plan(prompt, context, backend_url)
        except CopilotClientError as exc:
            wx.EndBusyCursor()
            wx.MessageBox(
                f"Backend error:\n\n{exc}",
                "KiPilot",
                wx.OK | wx.ICON_ERROR,
                parent,
            )
            return
        except Exception as exc:
            wx.EndBusyCursor()
            wx.MessageBox(
                f"Unexpected error:\n\n{exc}",
                "KiPilot",
                wx.OK | wx.ICON_ERROR,
                parent,
            )
            return
        finally:
            wx.EndBusyCursor()

        from kipilot.preview_wx import PreviewDialog
        preview = PreviewDialog(parent, result)
        preview.ShowModal()
        preview.Destroy()
