import pytest
from scripts.run_loop import run
from src.actions import ApprovalRequired, apply_staffing
from src.governance.audit_log import AuditLog
from src.governance.review_queue import ReviewQueue
from src.ward_sim import WardSim

def test_loop_runs_four_cycles_and_each_result_starts_the_next_cycle(tmp_path):
    rows = run(cycles=4, log_path=str(tmp_path / "log.jsonl"))
    assert [r["shift"] for r in rows] == [1, 2, 3, 4]

def test_understaffing_creates_strain_that_changes_the_next_shift():
    sim = WardSim(5)
    sim.next_shift(1)                       # far too few nurses
    assert sim.strain > 0

def test_staffing_model_outage_uses_the_simple_rule(tmp_path):
    rows = run(cycles=4, fail_cycle=3, log_path=str(tmp_path / "log.jsonl"))
    assert rows[2]["used_fallback"] and rows[2]["source"].startswith("baseline:")
    assert not rows[0]["used_fallback"]

def test_alarm_tells_a_person_and_switches_to_the_simple_rule(tmp_path):
    messages = []
    rows = run(cycles=4, spike_cycle=2, log_path=str(tmp_path / "log.jsonl"), notify=messages.append)
    assert "escalation_rate" in rows[1]["alarms"]
    assert any("charge_nurse" in m for m in messages)
    assert rows[2]["autochart_on_baseline"] and not rows[0]["autochart_on_baseline"]

def test_no_alarm_when_everything_is_normal(tmp_path):
    rows = run(cycles=4, log_path=str(tmp_path / "log.jsonl"), notify=lambda m: None)
    assert all(r["alarms"] == [] for r in rows)

@pytest.mark.compliance
def test_staffing_cannot_change_without_the_charge_nurse(tmp_path):
    sim, queue = WardSim(0), ReviewQueue()
    item = queue.submit("staffing", {}, "test")
    proposal = {"nurses": 6, "item": item}
    with pytest.raises(ApprovalRequired):
        apply_staffing(sim, proposal)                          # still pending
    queue.reject(item, "charge_nurse", "no")
    with pytest.raises(ApprovalRequired):
        apply_staffing(sim, proposal)                          # rejected
    item2 = queue.submit("staffing", {}, "test")
    queue.approve(item2, "charge_nurse", "ok")
    assert apply_staffing(sim, {"nurses": 6, "item": item2})["capacity"] == 30

def test_every_staffing_decision_is_in_the_audit_log_with_a_reviewer(tmp_path):
    path = tmp_path / "log.jsonl"
    rows = run(cycles=4, log_path=str(path))
    staffing = [e for e in AuditLog(path).entries() if e["feature"] == "staffing"]
    assert len(staffing) == len(rows) and all(e["reviewer"] == "charge_nurse" for e in staffing)