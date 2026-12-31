import math

PATIENTS_PER_NURSE = 5
PLAUSIBLE = {"hr": (20, 250), "spo2": (50, 100), "rr": (4, 60), "sbp": (40, 260), "temp": (30, 43)}

def autochart_baseline(reading):
    #Accept a reading if every number is in a believable range
    bad = [k for k, (lo, hi) in PLAUSIBLE.items() if reading.get(k) is not None and not lo <= reading[k] <= hi]
    return {"value": {"artefact": len(bad) > 0}, "confidence": 1.0, "source": "baseline:plausible_range"}


def staffing_baseline(n_patients):
    #One nurse for every 5 patients
    return {"value": {"nurses": math.ceil(n_patients / PATIENTS_PER_NURSE)}, "confidence": 1.0,
            "source": "baseline:1_nurse_per_5_patients"}