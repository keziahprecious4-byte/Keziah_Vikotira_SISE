"""Simple NEWS2 score from vital signs (higher = sicker). Person A replaces this with her version."""


def news2(r):
    s = 0
    s += 3 if r["rr"] <= 8 else 1 if r["rr"] <= 11 else 0 if r["rr"] <= 20 else 2 if r["rr"] <= 24 else 3
    s += 3 if r["spo2"] <= 91 else 2 if r["spo2"] <= 93 else 1 if r["spo2"] <= 95 else 0
    s += 3 if r["sbp"] <= 90 else 2 if r["sbp"] <= 100 else 1 if r["sbp"] <= 110 else 0 if r["sbp"] <= 219 else 3
    s += 3 if r["hr"] <= 40 else 1 if r["hr"] <= 50 else 0 if r["hr"] <= 90 else 1 if r["hr"] <= 110 else 2 if r["hr"] <= 130 else 3
    s += 3 if r["temp"] <= 35 else 1 if r["temp"] <= 36 else 0 if r["temp"] <= 38 else 1 if r["temp"] <= 39 else 2
    return s