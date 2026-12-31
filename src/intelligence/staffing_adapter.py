import math
import numpy as np
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from src.intelligence import ModelUnavailable
from src.intelligence.baseline import PATIENTS_PER_NURSE

MIN_HISTORY = 12   # four days of 3 shifts


class StaffingModel:
    name = "holt_winters@1"

    def predict(self, history):
        #history = workload of past shifts, oldest first
        if len(history) < MIN_HISTORY:
            raise ModelUnavailable(f"need {MIN_HISTORY} past shifts, got {len(history)}")
        fit = ExponentialSmoothing(np.array(history, float), seasonal="add", seasonal_periods=3,
                                   initialization_method="estimated").fit()
        forecast = float(fit.forecast(1)[0])
        spread = 1.96 * float(np.std(fit.resid, ddof=1))        # 95% prediction interval = forecast +- spread
        nurses = lambda load: max(1, math.ceil(max(load, 0) / PATIENTS_PER_NURSE))
        confidence = max(0.0, 1 - 2 * spread / max(forecast, 1))   # narrow interval = confident
        return {"value": {"nurses": nurses(forecast), "nurses_low": nurses(forecast - spread),
                          "nurses_high": nurses(forecast + spread), "forecast_load": round(forecast, 2)},
                "confidence": round(confidence, 3), "source": "model:" + self.name}