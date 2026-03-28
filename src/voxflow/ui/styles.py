from __future__ import annotations

from pathlib import Path

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")

from gi.repository import Gdk, Gtk

STYLESHEET_PATH = Path(__file__).resolve().parent / "assets" / "voxflow.css"


def stylesheet_path() -> Path:
    """Return the on-disk stylesheet used by the GTK application."""
    return STYLESHEET_PATH


def load_stylesheet() -> Gtk.CssProvider:
    """Load the application stylesheet into a Gtk CSS provider."""
    provider = Gtk.CssProvider()
    provider.load_from_path(str(stylesheet_path()))
    return provider


def apply_stylesheet(display: Gdk.Display | None = None) -> bool:
    """Apply the stylesheet to the active display when one is available."""
    active_display = display or Gdk.Display.get_default()
    if active_display is None:
        return False

    Gtk.StyleContext.add_provider_for_display(
        active_display,
        load_stylesheet(),
        Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
    )
    return True
