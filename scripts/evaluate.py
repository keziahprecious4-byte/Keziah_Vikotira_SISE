"""Does the smart system beat the simple rule, and can we trust its confidence?  Exit code 1 if it does not win."""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.intelligence.baseline import PATIENTS_PER_NURSE, autochart_baseline, staffing_baseline
from src.intelligence.staffing_adapter import StaffingModel
from src.pipeline import build_autochart
from src.ward_sim import WardSim

VITALS = ("hr", "spo2", "rr", "sbp", "temp")


def ece(confidences, correct, bins=5):
    #Expected calibration error. 0 = when the model says 80% sure it is right 80% of the time.
    conf, ok = np.array(confidences, float), np.array(correct, float)
    edges, total = np.linspace(0, 1, bins + 1), 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        inside = (conf >= lo) & ((conf < hi) if hi < 1 else (conf <= hi))
        if inside.any():
            total += inside.mean() * abs(conf[inside].mean() - ok[inside].mean())
    return float(total)


def recall_and_fpr(predicted, truth):
    predicted, truth = np.array(predicted, bool), np.array(truth, bool)
    recall = (predicted & truth).sum() / max(truth.sum(), 1)            # broken readings we caught
    fpr = (predicted & ~truth).sum() / max((~truth).sum(), 1)           # good readings wrongly flagged
    return float(recall), float(fpr)


def eval_autochart(seed=11, shifts=25):
    sim = WardSim(seed)
    model = build_autochart(sim)
    truth, model_says, rule_says, conf = [], [], [], []
    for _ in range(shifts):
        for rec in sim.measure(0.15):
            reading = {k: rec[k] for k in VITALS}
            p = model.predict(reading)
            truth.append(rec["artefact_truth"] is not None)
            model_says.append(p["value"]["artefact"])
            conf.append(p["confidence"])
            rule_says.append(autochart_baseline(reading)["value"]["artefact"])
        sim.next_shift(10)
    m_recall, m_fpr = recall_and_fpr(model_says, truth)
    b_recall, b_fpr = recall_and_fpr(rule_says, truth)
    right = np.array(model_says) == np.array(truth)
    return {"n": len(truth), "model_recall": m_recall, "model_fpr": m_fpr, "rule_recall": b_recall,
            "rule_fpr": b_fpr, "ece": ece(conf, right), "beats_baseline": m_recall > b_recall and m_fpr <= b_fpr + 0.05}


def eval_staffing(seed=7, shifts=66, warmup=24):
    #Pretend to forecast every shift from the shifts before it, then compare with the nurses really needed.
    sim = WardSim(seed)
    loads, patients = [], []
    for _ in range(shifts):
        sim.next_shift(10)                       # plenty of nurses, so no strain: a clean demand pattern
        loads.append(sim.load())
        patients.append(len(sim.patients))
    model = StaffingModel()
    need = lambda load: math.ceil(load / PATIENTS_PER_NURSE)
    model_err, rule_err, inside = [], [], []
    for t in range(warmup, shifts):
        p = model.predict(loads[:t])
        truth = need(loads[t])
        model_err.append(abs(p["value"]["nurses"] - truth))
        rule_err.append(abs(staffing_baseline(patients[t - 1])["value"]["nurses"] - truth))   # rule only sees last census
        inside.append(p["value"]["nurses_low"] <= truth <= p["value"]["nurses_high"])
    return {"n": len(model_err), "model_error": float(np.mean(model_err)), "rule_error": float(np.mean(rule_err)),
            "interval_coverage": float(np.mean(inside)), "beats_baseline": np.mean(model_err) < np.mean(rule_err)}


if __name__ == "__main__":
    a, s = eval_autochart(), eval_staffing()
    print(f"AUTO-CHART ({a['n']} readings)")
    print(f"  smart model: caught {a['model_recall']:.0%} of broken readings, wrongly flagged {a['model_fpr']:.1%} of good ones")
    print(f"  simple rule: caught {a['rule_recall']:.0%} of broken readings, wrongly flagged {a['rule_fpr']:.1%} of good ones")
    print(f"  calibration error (ECE) of the confidence: {a['ece']:.3f}   smart beats rule: {a['beats_baseline']}")
    print(f"STAFFING ({s['n']} forecasts)")
    print(f"  average error in nurses: smart {s['model_error']:.2f} vs rule {s['rule_error']:.2f}   smart beats rule: {s['beats_baseline']}")
    print(f"  the 95% range contained the truth {s['interval_coverage']:.0%} of the time")
    sys.exit(0 if a["beats_baseline"] and s["beats_baseline"] else 1)