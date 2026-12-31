import pandas as pd
from sklearn.covariance import EllipticEnvelope
from src.intelligence import ModelUnavailable

FEATURES = ["hr", "spo2", "rr", "sbp", "temp"]


class AutoChartModel:
    name = "elliptic_envelope@1"

    def __init__(self):
        self.model = None

    def fit(self, df):
        self.medians = df[FEATURES].median()
        self.model = EllipticEnvelope(contamination=0.01, random_state=0).fit(df[FEATURES].fillna(self.medians))
        return self

    def predict(self, reading):
        if self.model is None:
            raise ModelUnavailable("model is not trained")
        row, missing = [], 0
        for f in FEATURES:
            v = reading.get(f)
            if v is None or v != v:               # missing value (None or NaN): use the typical value
                v, missing = self.medians[f], missing + 1
            row.append(v)
        score = self.model.decision_function(pd.DataFrame([row], columns=FEATURES))[0]
        confidence = min(1.0, abs(score) / 10) * (1 - 0.2 * missing)   # far from the edge = sure; missing data = less sure
        return {"value": {"artefact": bool(score < 0)}, "confidence": round(float(confidence), 3),
                "source": "model:" + self.name}