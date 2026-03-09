"""
KiCad 9 IPC — tkinter preview dialog
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Read-only view of a SchematicPlan returned by the backend.
Uses tkinter (stdlib) + ttk for the component table.
"""

from __future__ import annotations

import tkinter as tk
import tkinter.ttk as ttk
from typing import Any


class PreviewDialog:
    """
    Blocking dialog that displays a PlanResponse dict.

    Usage::

        PreviewDialog(plan_response_dict).run()
    """

    def __init__(self, plan: dict[str, Any]) -> None:
        self._plan = plan

    def run(self) -> None:
        p = self._plan.get("plan", {})
        provider = self._plan.get("provider", "?")
        model = self._plan.get("model") or ""
        provider_str = provider + (f" / {model}" if model else "")

        root = tk.Tk()
        root.title("KiPilot — Plan Preview")
        root.resizable(True, True)
        root.minsize(720, 520)

        nb = ttk.Notebook(root)
        nb.pack(fill="both", expand=True, padx=8, pady=8)

        # ---- Summary tab -----------------------------------------------------
        summary_frame = ttk.Frame(nb)
        nb.add(summary_frame, text="Summary")

        tk.Label(
            summary_frame,
            text=f"Provider: {provider_str}",
            anchor="w",
            font=("TkFixedFont", 10, "bold"),
        ).pack(fill="x", padx=8, pady=(8, 2))

        summary_text = tk.Text(summary_frame, height=6, wrap="word", state="disabled")
        summary_text.pack(fill="both", expand=True, padx=8, pady=4)
        summary_text.config(state="normal")
        summary_text.insert("1.0", p.get("summary", ""))
        summary_text.config(state="disabled")

        # ---- Components tab --------------------------------------------------
        comp_frame = ttk.Frame(nb)
        nb.add(comp_frame, text=f"Components ({len(p.get('components', []))})")

        cols = ("ref", "value", "symbol", "footprint", "description")
        tree = ttk.Treeview(comp_frame, columns=cols, show="headings", height=14)
        widths = (60, 120, 200, 260, 260)
        for col, w in zip(cols, widths):
            tree.heading(col, text=col.capitalize())
            tree.column(col, width=w, minwidth=40)

        for c in p.get("components", []):
            tree.insert(
                "",
                "end",
                values=(
                    c.get("ref", ""),
                    c.get("value", ""),
                    c.get("symbol", ""),
                    c.get("footprint", ""),
                    c.get("description", ""),
                ),
            )

        comp_scroll = ttk.Scrollbar(comp_frame, orient="horizontal", command=tree.xview)
        tree.configure(xscrollcommand=comp_scroll.set)
        tree.pack(fill="both", expand=True, padx=4, pady=4)
        comp_scroll.pack(fill="x", padx=4)

        # ---- Nets tab --------------------------------------------------------
        nets_frame = ttk.Frame(nb)
        nb.add(nets_frame, text=f"Nets ({len(p.get('nets', []))})")

        nets_text = tk.Text(nets_frame, wrap="word", state="disabled", font=("TkFixedFont", 9))
        nets_scroll = ttk.Scrollbar(nets_frame, command=nets_text.yview)
        nets_text.configure(yscrollcommand=nets_scroll.set)
        nets_scroll.pack(side="right", fill="y")
        nets_text.pack(fill="both", expand=True, padx=4, pady=4)
        nets_text.config(state="normal")
        for net in p.get("nets", []):
            members = "  ".join(f"{m['ref']}.{m['pin']}" for m in net.get("members", []))
            nets_text.insert("end", f"{net.get('name', ''):<20} {members}\n")
        nets_text.config(state="disabled")

        # ---- Warnings tab ----------------------------------------------------
        warnings = p.get("warnings", [])
        warn_frame = ttk.Frame(nb)
        nb.add(warn_frame, text=f"Warnings ({len(warnings)})")

        warn_text = tk.Text(
            warn_frame,
            wrap="word",
            state="disabled",
            foreground="#cc6600" if warnings else "#007700",
        )
        warn_text.pack(fill="both", expand=True, padx=4, pady=4)
        warn_text.config(state="normal")
        if warnings:
            for w in warnings:
                warn_text.insert("end", f"• {w}\n")
        else:
            warn_text.insert("end", "No warnings.")
        warn_text.config(state="disabled")

        # ---- Close button ----------------------------------------------------
        tk.Button(root, text="Close", command=root.destroy, width=12).pack(
            side="right", padx=10, pady=(0, 8)
        )

        root.mainloop()
