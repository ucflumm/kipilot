"""
KiCad 9 IPC — tkinter prompt dialog
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Shown when the plugin is launched as an external process by KiCad 9.
Uses tkinter (Python stdlib) — no wx dependency needed.
"""

from __future__ import annotations

import json
import tkinter as tk
import tkinter.messagebox as mbox
from pathlib import Path
from typing import Any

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


class PromptDialog:
    """
    tkinter prompt + config dialog.

    Usage::

        dlg = PromptDialog()
        if dlg.run():
            prompt = dlg.prompt
            url = dlg.backend_url
    """

    def __init__(self) -> None:
        self._result: bool = False
        self.prompt: str = ""
        self.backend_url: str = _DEFAULT_BACKEND_URL

    def run(self) -> bool:
        """
        Display the dialog.  Returns True if the user clicked Generate,
        False if they cancelled.  Blocks until the dialog is closed.
        """
        cfg = _load_config()
        saved_url = cfg.get("backend_url", _DEFAULT_BACKEND_URL)

        root = tk.Tk()
        root.title("KiPilot")
        root.resizable(True, True)
        root.minsize(500, 300)

        # ---- Prompt ----------------------------------------------------------
        tk.Label(root, text="Describe the circuit you want to add:", anchor="w").pack(
            fill="x", padx=10, pady=(10, 2)
        )
        prompt_text = tk.Text(root, height=6, wrap="word")
        prompt_text.pack(fill="both", expand=True, padx=10, pady=(0, 6))

        # ---- Backend URL -----------------------------------------------------
        url_frame = tk.Frame(root)
        url_frame.pack(fill="x", padx=10, pady=(0, 6))
        tk.Label(url_frame, text="Backend URL:").pack(side="left")
        url_var = tk.StringVar(value=saved_url)
        tk.Entry(url_frame, textvariable=url_var, width=40).pack(side="left", padx=(4, 0))

        # ---- Buttons ---------------------------------------------------------
        btn_frame = tk.Frame(root)
        btn_frame.pack(fill="x", padx=10, pady=(0, 10))

        def on_generate() -> None:
            p = prompt_text.get("1.0", "end").strip()
            if not p:
                mbox.showwarning("KiPilot", "Please enter a prompt first.")
                return
            self.prompt = p
            self.backend_url = url_var.get().strip() or _DEFAULT_BACKEND_URL
            cfg["backend_url"] = self.backend_url
            _save_config(cfg)
            self._result = True
            root.destroy()

        def on_cancel() -> None:
            root.destroy()

        tk.Button(btn_frame, text="Generate Plan", command=on_generate).pack(
            side="right", padx=(4, 0)
        )
        tk.Button(btn_frame, text="Cancel", command=on_cancel).pack(side="right")

        root.mainloop()
        return self._result
