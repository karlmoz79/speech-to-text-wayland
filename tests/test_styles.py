from __future__ import annotations

from voxflow.ui.styles import load_stylesheet, stylesheet_path


def test_stylesheet_exists_and_loads_without_errors() -> None:
    path = stylesheet_path()

    assert path.is_file()
    provider = load_stylesheet()

    assert provider is not None
