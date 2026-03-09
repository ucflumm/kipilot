"""
KiCad 8 — wxPython prompt dialog
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Shown when the user clicks the KiPilot toolbar button inside
KiCad 8 (embedded Python / ActionPlugin model).

Intentionally uses only wx (already loaded by KiCad) and stdlib.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

try:
    import wx  # type: ignore[import-untyped]  # wx is provided by KiCad
except ImportError:
    wx = None  # type: ignore[assignment]  # allows importing outside KiCad for tests

_CONFIG_PATH = Path.home() / ".config" / "kipilot" / "config.json"
_DEFAULT_BACKEND_URL = "http://127.0.0.1:8000"


def _load_config() -> dict[str, Any]:
    if _CONFIG_PATH.exists():
        try:
            return json.loads(_CONFIG_PATH.read_text())
        except Exception:
            pass
    return {}


def _save_config(cfg: dict[str, Any]) -> None:
    _CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    _CONFIG_PATH.write_text(json.dumps(cfg, indent=2))


class PromptDialog(wx.Dialog):  # type: ignore[misc]
    """
    Modal dialog that collects the user prompt and backend URL.

    After ``ShowModal()`` returns ``wx.ID_OK``, read:
        dialog.prompt        — str
        dialog.backend_url   — str
    """

    def __init__(self, parent: Any) -> None:
        super().__init__(
            parent,
            title="KiPilot",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        cfg = _load_config()
        self._backend_url = cfg.get("backend_url", _DEFAULT_BACKEND_URL)
        self._build_ui()
        self.SetMinSize((500, 300))
        self.Fit()

    def _build_ui(self) -> None:
        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)

        # ---- Prompt ----------------------------------------------------------
        vbox.Add(wx.StaticText(panel, label="Describe the circuit you want to add:"),
                 flag=wx.ALL, border=8)
        self._prompt_ctrl = wx.TextCtrl(
            panel,
            style=wx.TE_MULTILINE | wx.TE_PROCESS_ENTER,
            size=(-1, 100),
        )
        vbox.Add(self._prompt_ctrl, proportion=1, flag=wx.EXPAND | wx.LEFT | wx.RIGHT, border=8)

        # ---- Backend URL -----------------------------------------------------
        url_box = wx.BoxSizer(wx.HORIZONTAL)
        url_box.Add(wx.StaticText(panel, label="Backend URL:"),
                    flag=wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, border=4)
        self._url_ctrl = wx.TextCtrl(panel, value=self._backend_url)
        url_box.Add(self._url_ctrl, proportion=1, flag=wx.EXPAND)
        vbox.Add(url_box, flag=wx.EXPAND | wx.ALL, border=8)

        # ---- Buttons ---------------------------------------------------------
        btn_sizer = wx.StdDialogButtonSizer()
        ok_btn = wx.Button(panel, wx.ID_OK, label="Generate Plan")
        ok_btn.SetDefault()
        cancel_btn = wx.Button(panel, wx.ID_CANCEL)
        btn_sizer.AddButton(ok_btn)
        btn_sizer.AddButton(cancel_btn)
        btn_sizer.Realize()
        vbox.Add(btn_sizer, flag=wx.ALIGN_RIGHT | wx.ALL, border=8)

        panel.SetSizer(vbox)

        ok_btn.Bind(wx.EVT_BUTTON, self._on_ok)

    def _on_ok(self, _event: Any) -> None:
        prompt = self._prompt_ctrl.GetValue().strip()
        if not prompt:
            wx.MessageBox(
                "Please enter a prompt before generating a plan.",
                "KiPilot",
                wx.OK | wx.ICON_WARNING,
            )
            return

        # Persist the backend URL
        cfg = _load_config()
        cfg["backend_url"] = self._url_ctrl.GetValue().strip()
        _save_config(cfg)

        self.EndModal(wx.ID_OK)

    @property
    def prompt(self) -> str:
        return self._prompt_ctrl.GetValue().strip()

    @property
    def backend_url(self) -> str:
        return self._url_ctrl.GetValue().strip() or _DEFAULT_BACKEND_URL
