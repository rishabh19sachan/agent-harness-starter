"""08 Observability & cost: one trace line per step + run summary."""
import json
import time
from pathlib import Path


class Tracer:
    def __init__(self, workspace: Path, run_id: str, price_in=0.0, price_out=0.0):
        self.path = Path(workspace) / ".harness" / "traces.jsonl"
        self.run_id = run_id
        self.price_in, self.price_out = price_in, price_out  # $ per 1M tokens
        self.totals = {"steps": 0, "prompt_tokens": 0, "completion_tokens": 0,
                       "latency_ms": 0, "errors": 0, "cost_usd": 0.0}

    def record(self, step, action, usage, latency_ms, error=None, **extra):
        cost = (usage.get("prompt_tokens", 0) * self.price_in
                + usage.get("completion_tokens", 0) * self.price_out) / 1e6
        t = self.totals
        t["steps"] += 1
        t["prompt_tokens"] += usage.get("prompt_tokens", 0)
        t["completion_tokens"] += usage.get("completion_tokens", 0)
        t["latency_ms"] += latency_ms
        t["errors"] += 1 if error else 0
        t["cost_usd"] = round(t["cost_usd"] + cost, 6)
        with open(self.path, "a") as f:
            f.write(json.dumps({"run": self.run_id, "ts": time.time(), "step": step,
                                "action": action, "latency_ms": latency_ms,
                                **usage, "cost_usd": round(cost, 6),
                                "error": error, **extra}) + "\n")

    def summary(self):
        return self.totals
