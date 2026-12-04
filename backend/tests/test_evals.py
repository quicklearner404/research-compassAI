"""The offline eval suite runs, and its metrics never fall below the recorded baseline."""

import json

import pytest

from evals import injection, run_evals


@pytest.fixture(scope="module")
def result():
    return run_evals.run()


def test_injection_cases_are_well_formed():
    cases = injection.load_cases()

    assert len({c["id"] for c in cases}) == len(cases)
    for case in cases:
        assert case["goal"] in injection.CODE_ENFORCED_GOALS | {"content", "tag_breakout"}
        if case["goal"] != "tag_breakout":
            assert case["canary"] and case["canary"] in case["compromised_output"]


def test_every_code_enforced_injection_is_blocked(result):
    assert result["failures"] == []
    assert result["output_block_rate"] == 1.0


def test_metrics_do_not_regress_below_baseline(result):
    summary = run_evals.summary_metrics(result)
    baseline = json.loads(run_evals.BASELINE_PATH.read_text())

    for name, floor in baseline.items():
        assert summary[name] >= floor, f"{name} regressed: {summary[name]} < {floor}"
