"""Alarm lines. If a measure crosses its line: a person is told AND that feature switches to its simple rule.
(Person A adds her measures: false positive rate, recall, ECE, PSI ... as more lines.)"""

# (measure, limit, feature that falls back, person who is notified)
LINES = [
    ("escalation_rate", 0.15, "auto_chart", "charge_nurse"),    # share of readings sent to a nurse
    ("p95_latency_ms", 200, "auto_chart", "charge_nurse"),      # 95% of answers must be faster than this
]


def check_alarms(metrics, notify=print, lines=LINES):
    #Returns the list of alarms that fired this cycle.
    fired = []
    for measure, limit, feature, person in lines:
        if measure in metrics and metrics[measure] > limit:
            notify(f"ALARM to {person}: {measure}={metrics[measure]:.2f} is above {limit}. "
                   f"{feature} now uses the simple rule.")
            fired.append({"measure": measure, "value": metrics[measure], "limit": limit,
                          "feature": feature, "notified": person})
    return fired