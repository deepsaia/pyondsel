"""Shared test fixtures: locate the bundled reference ASMT models."""

from pathlib import Path

import pytest

_DATA = Path(__file__).parent / "data"


@pytest.fixture
def data_dir() -> Path:
    """Directory of reference .asmt models used across the tests."""
    return _DATA


@pytest.fixture
def reference_asmt():
    """Return a loader: name -> the reference model's ASMT text."""
    def _load(name: str) -> str:
        return (_DATA / f"{name}.asmt").read_text()
    return _load
