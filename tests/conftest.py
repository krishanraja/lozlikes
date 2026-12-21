import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def config():
    return json.loads((ROOT / "config.json").read_text())
