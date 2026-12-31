from scripts.evaluate import ece, eval_autochart, eval_staffing

def test_ece_is_0_when_confidence_matches_reality():
    assert ece([1.0] * 10, [1] * 10) == 0.0
    assert ece([1.0] * 10, [0] * 10) == 1.0

def test_autochart_beats_the_simple_rule_and_is_calibrated():
    r = eval_autochart()
    assert r["beats_baseline"] and r["ece"] < 0.15

def test_staffing_beats_the_simple_rule_and_its_range_is_trustworthy():
    r = eval_staffing()
    assert r["beats_baseline"] and r["interval_coverage"] >= 0.85