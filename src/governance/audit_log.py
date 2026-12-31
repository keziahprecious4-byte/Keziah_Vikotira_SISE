"""Pattern 1: decision audit log (AI Act Art 12, Product Liability Directive evidence).
Every decision is written down: what, which model, how sure, what happened, who reviewed."""
import json
import time
from pathlib import Path


class AuditLog:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, feature, model, source, value, confidence, outcome, reviewer=None, **extra):
        entry = {"time": round(time.time(), 2), "feature": feature, "model": model, "source": source,
                 "value": value, "confidence": confidence, "outcome": outcome, "reviewer": reviewer, **extra}
        with self.path.open("a") as f:
            f.write(json.dumps(entry) + "\n")

    def entries(self):
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text().splitlines() if line.strip()]