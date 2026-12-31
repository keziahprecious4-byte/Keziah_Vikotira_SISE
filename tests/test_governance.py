import pandas as pd
import pytest
from src.governance.audit_log import AuditLog
from src.governance.deidentify import check_no_identifiers, deidentify
from src.governance.review_queue import ReviewQueue
from src.ward_sim import WardSim

@pytest.mark.compliance
def test_names_and_ids_are_removed_before_training():
    raw = WardSim(1).training_data(100)
    safe = deidentify(raw)
    check_no_identifiers(safe, names=raw["name"], ids=raw["patient_id"])     # raises if anything leaked

@pytest.mark.compliance
def test_the_leak_check_really_fails_when_a_name_gets_through():
    leaky = pd.DataFrame({"patient_id": ["P-1"], "note": ["Anna Berger"]})
    with pytest.raises(AssertionError):
        check_no_identifiers(leaky, names=["Anna Berger"], ids=[])

@pytest.mark.compliance
def test_audit_log_keeps_model_confidence_outcome_and_reviewer(tmp_path):
    log = AuditLog(tmp_path / "log.jsonl")
    log.record("staffing", "holt_winters@1", "model:holt_winters@1", {"nurses": 5}, 0.8, "approved", "charge_nurse")
    entry = log.entries()[0]
    for field in ("model", "confidence", "outcome", "reviewer", "time"):
        assert field in entry

@pytest.mark.compliance
def test_review_needs_a_named_person_and_a_written_reason():
    q = ReviewQueue()
    item = q.submit("staffing", {}, "test")
    with pytest.raises(ValueError):
        q.approve(item, "charge_nurse", "   ")
    with pytest.raises(ValueError):
        q.approve(item, "", "ok")
    q.approve(item, "charge_nurse", "matches the census")
    with pytest.raises(ValueError):
        q.reject(item, "charge_nurse", "changed my mind")        # a closed item cannot be reopened