from agentcrash.evaluation.calibration import agreement, parse_judge


def test_judge_errors_and_coverage():
    assert parse_judge("broken")["status"] == "error"
    assert (
        parse_judge(
            '{"dimension":"communication","score":null,"evidence_event_ids":[],"rationale":"uncertain","abstain":true}'
        )["status"]
        == "abstention"
    )
    result = agreement([(True, True), (False, False), (True, None)])
    assert result["kappa"] == 1
    assert result["coverage"] == 2 / 3
