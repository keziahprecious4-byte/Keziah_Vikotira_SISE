"""A made-up hospital ward. It reacts to our actions: too few nurses 
-> strain -> a busier, sicker ward next shift. All patients are invented."""
import numpy as np
import pandas as pd

FIRST = ["Anna", "Jonas", "Mara", "Luca", "Eva", "Tomas", "Nina", "Paul", "Iris", "Felix"]
LAST = ["Berger", "Novak", "Huber", "Weiss", "Bauer", "Kral", "Moser", "Fuchs", "Gruber", "Pichler"]
SHIFT_EXTRA = [3, 0, -3]    # day shift is busiest, night is quietest
PATIENTS_PER_NURSE = 5


class WardSim:
    def __init__(self, seed=0):
        self.rng = np.random.default_rng(seed)
        self.shift, self.nurses, self.strain = 0, 4, 0.0
        self.patients = self._new_patients()

    def _new_patient(self):
        r = self.rng
        sickness = min(1.0, r.beta(1.2, 6) + 0.2 * self.strain)   # 0 = healthy, 1 = very sick
        return {"patient_id": f"MRN{r.integers(10**6, 10**7)}",
                "name": f"{r.choice(FIRST)} {r.choice(LAST)}", "sickness": float(sickness)}

    def _new_patients(self):
        n = round(20 + SHIFT_EXTRA[self.shift % 3] + self.rng.normal(0, 0.7) + 2 * self.strain)
        return [self._new_patient() for _ in range(n)]

    def load(self):
        #How much work the ward is: number of patients, sick patients count extra.
        return len(self.patients) + 0.5 * sum(p["sickness"] > 0.45 for p in self.patients)

    def _vitals(self, s):
        r = self.rng
        return {"hr": 72 + 60 * s + r.normal(0, 6), "rr": 15 + 14 * s + r.normal(0, 1.5),
                "spo2": min(100, 98 - 8 * s + r.normal(0, 0.8)), "sbp": 125 - 30 * s + r.normal(0, 8),
                "temp": 36.8 + 1.5 * s + r.normal(0, 0.25)}

    def measure(self, artefact_rate=0.04):
        #Bedside monitors send one reading per patient. Some readings are wrong (broken sensor).
        records = []
        for p in self.patients:
            v, truth = self._vitals(p["sickness"]), None
            if self.rng.random() < artefact_rate:
                if self.rng.random() < 0.5:
                    truth, v["spo2"] = "gross", 0.0                          # sensor fell off
                else:
                    truth, v["hr"] = "subtle", self.rng.uniform(185, 215)    # looks possible, but does not fit the rest
            records.append({"patient_id": p["patient_id"], "name": p["name"], "shift": self.shift,
                            "source": "bedside_monitor", "artefact_truth": truth,
                            **{k: round(float(x), 1) for k, x in v.items()}})
        return records

    def training_data(self, n=1500):
        rows = []
        for _ in range(n):
            p = self._new_patient()
            rows.append({"patient_id": p["patient_id"], "name": p["name"],
                         **{k: round(float(x), 1) for k, x in self._vitals(p["sickness"]).items()}})
        return pd.DataFrame(rows)

    def past_loads(self, n=21):
        #Fake history of past shift workloads, so the forecast has something to learn from.
        return [round(21 + SHIFT_EXTRA[i % 3] + float(self.rng.normal(0, 0.7)), 2) for i in range(n)]

    def next_shift(self, nurses):
        #Move to the next shift with this many nurses. The result becomes the next input.
        self.shift += 1
        self.nurses = nurses
        self.patients = self._new_patients()
        load, capacity = self.load(), nurses * PATIENTS_PER_NURSE
        overtime = max(0.0, load - capacity) * 0.5
        self.strain = 0.6 * self.strain + 0.4 * min(1.0, overtime / 4)
        return {"shift": self.shift, "load": round(load, 1), "capacity": capacity,
                "overtime_h": round(overtime, 1), "strain": round(self.strain, 2)}