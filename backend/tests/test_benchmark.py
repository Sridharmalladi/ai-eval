import json

import pytest
from agentcrash.benchmark.loader import load_benchmark


def test_benchmark():
    cases = load_benchmark()
    assert len(cases) == 24
    assert sum(c.split == "holdout" for c in cases) == 8
    assert all(c.review_status == "draft" for c in cases)


def test_duplicate_rejected(tmp_path):
    (tmp_path / "a.json").write_text(json.dumps(load_benchmark()[0].model_dump()))
    (tmp_path / "manifest.json").write_text('{"cases":["a.json","a.json"]}')
    with pytest.raises(ValueError, match="Duplicate"):
        load_benchmark(tmp_path)
