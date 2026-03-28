from __future__ import annotations

from .application import VoxFlowApplication


def main() -> int:
    """Run the VoxFlow desktop application."""
    application = VoxFlowApplication()
    return application.run(None)
