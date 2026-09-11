"""Shared fixtures: isolate the per-user ``~/.grunty`` config/sessions dir so
tests never read or write the real user config.

``Path.home()`` reads ``USERPROFILE`` on Windows, so patching that env var
redirects every ``~/.grunty/...`` path produced by the code under test.
"""

import sys
from pathlib import Path

import pytest

# Make the workspace root importable (``import src``) for tests.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture
def fake_home(tmp_path, monkeypatch):
    """Redirect ``Path.home()`` into ``tmp_path`` so config is isolated."""
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    return tmp_path


@pytest.fixture
def fake_dotenv_dir(tmp_path, monkeypatch):
    """Point ``load_dotenv`` (which uses ``os.getcwd``) at an empty temp dir so
    the repo's ``.env`` (with real keys) never leaks into tests."""
    monkeypatch.chdir(tmp_path)
    return tmp_path
