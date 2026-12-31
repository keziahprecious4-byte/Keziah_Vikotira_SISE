import numpy as np
import pytest
from src.decision import decide
from src.intelligence import ModelUnavailable
from src.intelligence.baseline import staffing_baseline
from src.intelligence.staffing_adapter import StaffingModel
from src.ward_sim import WardSim

def test_forecast_has_a_range_and_sensible_size():
    p = StaffingModel().predict(WardSim(3).past_loads(24))
    v = p["value"]
    assert v["nurses_low"] <= v["nurses"] <= v["nurses_high"] and 3 <= v["nurses"] <= 7

def test_not_enough_history_means_fallback():
    with pytest.raises(ModelUnavailable):
        StaffingModel().predict([20.0] * 5)
    d = decide(lambda: StaffingModel().predict([20.0] * 5), lambda: staffing_baseline(21), always_review=True)
    assert d["used_fallback"] and d["result"]["value"]["nurses"] == 5 and d["needs_review"]

def test_low_confidence_uses_the_rule_and_asks_a_human():
    messy = list(np.random.default_rng(1).uniform(5, 40, 24))     # no clear pattern -> model is unsure
    d = decide(lambda: StaffingModel().predict(messy), lambda: staffing_baseline(20))
    assert d["used_fallback"] and d["needs_review"] and "low confidence" in d["reason"]

def test_the_rule_is_one_nurse_per_five_patients():
    assert [staffing_baseline(n)["value"]["nurses"] for n in (1, 5, 6, 20, 21)] == [1, 1, 2, 4, 5]