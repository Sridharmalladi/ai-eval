import pytest
from agentcrash.evaluation.statistics import paired_compare, summarize


def test_paired_clusters():
    a = [
        {
            "scenario_id": str(i),
            "scenario_hash": "h",
            "initial_hash": "s",
            "fault": "none",
            "repeat_index": r,
            "success": False,
        }
        for i in range(2)
        for r in range(3)
    ]
    b = [{**r, "success": True} for r in a]
    result = paired_compare(a, b)
    assert result["paired_difference"] == 1
    assert result["ci"] == [1, 1]
    assert result["independent_scenarios"] == 2
    with pytest.raises(ValueError):
        paired_compare(a, b[:-1])
    assert summarize([])["success_rate"] is None
