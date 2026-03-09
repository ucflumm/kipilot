"""
KiCad 8 — wxPython preview dialog
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Displays a read-only view of a SchematicPlan returned by the backend.
Uses wx (already loaded by KiCad 8).
"""

from __future__ import annotations

from typing import Any

try:
    import wx  # type: ignore[import-untyped]
    import wx.html  # type: ignore[import-untyped]
except ImportError:
    wx = None  # type: ignore[assignment]


def _plan_to_html(plan: dict[str, Any]) -> str:
    """Convert a raw PlanResponse dict to simple HTML for display."""
    provider = plan.get("provider", "?")
    model = plan.get("model") or ""
    p = plan.get("plan", {})
    summary = p.get("summary", "")
    components = p.get("components", [])
    nets = p.get("nets", [])
    warnings = p.get("warnings", [])

    provider_str = f"{provider}" + (f" / {model}" if model else "")

    html_parts = [
        "<html><body style='font-family:monospace;font-size:10pt'>",
        f"<h3>KiPilot &mdash; Schematic Plan</h3>",
        f"<p><b>Provider:</b> {provider_str}</p>",
        f"<p><b>Summary:</b> {summary}</p>",
    ]

    # Components table
    if components:
        html_parts.append("<h4>Components</h4>")
        html_parts.append(
            "<table border='1' cellspacing='0' cellpadding='4'>"
            "<tr><th>Ref</th><th>Value</th><th>Symbol</th><th>Footprint</th><th>Description</th></tr>"
        )
        for c in components:
            html_parts.append(
                f"<tr>"
                f"<td>{c.get('ref','')}</td>"
                f"<td>{c.get('value','')}</td>"
                f"<td>{c.get('symbol','')}</td>"
                f"<td>{c.get('footprint','')}</td>"
                f"<td>{c.get('description','')}</td>"
                f"</tr>"
            )
        html_parts.append("</table>")

    # Nets
    if nets:
        html_parts.append("<h4>Nets</h4><ul>")
        for net in nets:
            members = ", ".join(
                f"{m['ref']}.{m['pin']}" for m in net.get("members", [])
            )
            html_parts.append(f"<li><b>{net.get('name','')}</b>: {members}</li>")
        html_parts.append("</ul>")

    # Warnings
    if warnings:
        html_parts.append(
            "<h4 style='color:#cc6600'>Warnings</h4><ul style='color:#cc6600'>"
        )
        for w in warnings:
            html_parts.append(f"<li>{w}</li>")
        html_parts.append("</ul>")
    else:
        html_parts.append("<p style='color:green'><i>No warnings.</i></p>")

    html_parts.append("</body></html>")
    return "".join(html_parts)


class PreviewDialog(wx.Dialog):  # type: ignore[misc]
    """Read-only dialog displaying a SchematicPlan."""

    def __init__(self, parent: Any, plan: dict[str, Any]) -> None:
        super().__init__(
            parent,
            title="KiPilot — Plan Preview",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self._plan = plan
        self._build_ui()
        self.SetMinSize((700, 500))
        self.Fit()

    def _build_ui(self) -> None:
        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)

        html_win = wx.html.HtmlWindow(panel, size=(680, 420))
        html_win.SetPage(_plan_to_html(self._plan))
        vbox.Add(html_win, proportion=1, flag=wx.EXPAND | wx.ALL, border=8)

        close_btn = wx.Button(panel, wx.ID_OK, label="Close")
        close_btn.SetDefault()
        vbox.Add(close_btn, flag=wx.ALIGN_RIGHT | wx.ALL, border=8)

        panel.SetSizer(vbox)
        close_btn.Bind(wx.EVT_BUTTON, lambda _: self.EndModal(wx.ID_OK))
