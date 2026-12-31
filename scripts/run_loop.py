"""Run the smart ward loop. One cycle = one shift:
 1. bedside readings come in -> model checks each one -> odd ones go to a nurse
 2. measures are compared with alarm lines (alarm = tell a person + use the simple rule)
 3. workload of this shift is added to the history -> model forecasts the next shift -> charge nurse approves
 4. the ward changes (next shift starts with that many nurses) -> new readings next cycle
Demo switches: --spike-cycle N (many broken sensors -> alarm), --fail-cycle N (staffing model down -> fallback)."""
import argparse
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.actions import apply_staffing, chart_entry, propose_staffing
from src.decision import decide
from src.governance.audit_log import AuditLog
from src.governance.review_queue import ReviewQueue
from src.intelligence import ModelUnavailable
from src.intelligence.baseline import autochart_baseline, staffing_baseline
from src.intelligence.staffing_adapter import StaffingModel
from src.monitoring.alarms import check_alarms
from src.pipeline import build_autochart
from src.signals.news2 import news2
from src.ward_sim import WardSim

VITALS = ("hr", "spo2", "rr", "sbp", "temp")


def nurse_checks(record):
    #Stand-in for the nurse at the bedside: rejects readings that really are broken sensors.
    if record["artefact_truth"]:
        return False, "re-measure: sensor problem"
    return True, "reading matches the patient"


def charge_nurse_checks(proposal):
    #Stand-in for the charge nurse: approves unless the change is bigger than 2 nurses.
    if abs(proposal["nurses"] - proposal["current"]) > 2:
        return False, "change too big, keep the current roster"
    return True, "looks right for the expected workload"


def run(cycles=4, spike_cycle=0, fail_cycle=0, seed=0, log_path="data/audit_log.jsonl", notify=print):
    Path(log_path).unlink(missing_ok=True)
    sim, queue, log = WardSim(seed), ReviewQueue(), AuditLog(log_path)
    autochart, staffing = build_autochart(sim), StaffingModel()
    chart, history, forced, rows = [], sim.past_loads(), set(), []

    for cycle in range(1, cycles + 1):
        # 1) auto-charting
        readings = sim.measure(0.35 if cycle == spike_cycle else 0.04)
        sent_to_nurse, times = 0, []
        on_baseline = "auto_chart" in forced            # was the alarm switched on before this cycle?
        for rec in readings:
            reading = {k: rec[k] for k in VITALS}

            def model_call():
                if "auto_chart" in forced:
                    raise ModelUnavailable("an alarm switched auto-charting to the simple rule")
                start = time.perf_counter()
                result = autochart.predict(reading)
                times.append((time.perf_counter() - start) * 1000)
                return result

            d = decide(model_call, lambda: autochart_baseline(reading), review_if=lambda r: r["value"]["artefact"])
            if d["needs_review"]:
                sent_to_nurse += 1
                item = queue.submit("auto_chart", {"record": rec}, d["reason"])
                ok, why = nurse_checks(rec)
                (queue.approve if ok else queue.reject)(item, "nurse_on_duty", why)
                if ok:
                    chart_entry(chart, rec, "nurse_confirmed")
                outcome, reviewer = ("approved" if ok else "rejected"), "nurse_on_duty"
            else:
                chart_entry(chart, rec, "auto")
                outcome, reviewer = "charted", None
            log.record("auto_chart", autochart.name, d["result"]["source"], d["result"]["value"],
                       d["result"]["confidence"], outcome, reviewer, cycle=cycle)

        # 2) monitoring: measure, compare with alarm lines
        forced.clear()                                   # the model gets another try next cycle...
        metrics = {"escalation_rate": sent_to_nurse / len(readings),
                   "p95_latency_ms": float(np.percentile(times, 95)) if times else 0.0}
        alarms = check_alarms(metrics, notify)           # ...unless an alarm fires now
        for a in alarms:
            forced.add(a["feature"])
            log.record("monitoring", "alarm_lines@1", "alarm", a, 1.0, "person_notified_and_fallback", a["notified"], cycle=cycle)

        # 3) staffing for the next shift
        sick = sum(news2(r) >= 5 for r in chart if r["shift"] == sim.shift)
        history.append(len(sim.patients) + 0.5 * sick)   # this shift's workload becomes model input

        def staffing_call():
            if cycle == fail_cycle:
                raise ModelUnavailable("simulated outage")
            return staffing.predict(history)

        d = decide(staffing_call, lambda: staffing_baseline(len(sim.patients)), always_review=True)
        proposal = propose_staffing(d, sim.shift + 1, sim.nurses, queue)
        ok, why = charge_nurse_checks(proposal)
        (queue.approve if ok else queue.reject)(proposal["item"], "charge_nurse", why)
        log.record("staffing", staffing.name, d["result"]["source"], d["result"]["value"], d["result"]["confidence"],
                   "approved" if ok else "rejected", "charge_nurse", cycle=cycle, reason=d["reason"])

        # 4) action changes the ward
        result = apply_staffing(sim, proposal) if ok else sim.next_shift(sim.nurses)
        rows.append({"cycle": cycle, "nurses": proposal["nurses"], "source": proposal["source"],
                     "used_fallback": d["used_fallback"], "approved": ok, "sent_to_nurse": sent_to_nurse,
                     "autochart_on_baseline": on_baseline, "alarms": [a["measure"] for a in alarms],
                     **metrics, **result})
        print(f"cycle {cycle}: {proposal['nurses']} nurses via {proposal['source']} -> "
              f"{'approved' if ok else 'rejected'}; {sent_to_nurse} readings to a nurse; "
              f"load {result['load']} vs capacity {result['capacity']}, overtime {result['overtime_h']} h")
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--cycles", type=int, default=4)
    p.add_argument("--spike-cycle", type=int, default=0, help="cycle with many broken sensors (triggers the alarm)")
    p.add_argument("--fail-cycle", type=int, default=0, help="cycle where the staffing model is down")
    a = p.parse_args()
    run(a.cycles, a.spike_cycle, a.fail_cycle)