from src.decision import decide
from src.intelligence import ModelUnavailable
from src.intelligence.autochart_adapter import AutoChartModel
from src.intelligence.baseline import autochart_baseline
from src.pipeline import build_autochart
from src.ward_sim import WardSim

NORMAL = {"hr": 76, "spo2": 97, "rr": 16, "sbp": 124, "temp": 36.8}
model = build_autochart(WardSim(0))


def test_answer_has_value_confidence_and_source():
    p = model.predict(NORMAL)
    assert set(p) == {"value", "confidence", "source"} and 0 <= p["confidence"] <= 1


def test_normal_reading_is_accepted():
    assert model.predict(NORMAL)["value"]["artefact"] is False


def test_model_catches_a_broken_sensor_the_simple_rule_misses():
    odd = {**NORMAL, "hr": 200}                      # heart rate 200 is possible, but not with normal everything else
    assert autochart_baseline(odd)["value"]["artefact"] is False
    assert model.predict(odd)["value"]["artefact"] is True


def test_missing_values_are_handled_and_lower_the_confidence():
    full = model.predict(NORMAL)["confidence"]
    part = model.predict({**NORMAL, "rr": None, "temp": float("nan")})
    assert part["confidence"] < full


def test_untrained_model_falls_back_to_the_simple_rule():
    d = decide(lambda: AutoChartModel().predict(NORMAL), lambda: autochart_baseline(NORMAL))
    assert d["used_fallback"] and d["result"]["source"].startswith("baseline:")