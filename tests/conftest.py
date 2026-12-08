import shutil
from pathlib import Path

import pytest

from sdm import ROOT
from sdm.generate import generate
from sdm.pipeline import run


@pytest.fixture(scope="session")
def legacy(tmp_path_factory):
    """A fresh synthetic export with a different seed than the committed one."""
    base = tmp_path_factory.mktemp("sdm")
    data = base / "data" / "legacy"
    stats = generate(data, seed=7)
    return data, stats


@pytest.fixture(scope="session")
def runs(legacy, tmp_path_factory):
    data, _ = legacy
    out = tmp_path_factory.mktemp("runs")
    s1 = run(ROOT / "mapping" / "model_v1.yaml", 1, data, out)
    s2 = run(ROOT / "mapping" / "model.yaml", 2, data, out)
    return out, s1, s2
