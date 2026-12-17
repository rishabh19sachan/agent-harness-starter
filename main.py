#!/usr/bin/env python3
"""AI Agent = LLM + Harness.

  python main.py                                  # offline mock LLM, approval auto-deny
  python main.py --llm openai --approval prompt   # real model, ask before risky actions
  python main.py --resume                         # continue after a crash/kill
"""
import argparse
import json
from pathlib import Path

from harness import Budget, Harness
from harness.llm import build_llm

ROOT = Path(__file__).parent

p = argparse.ArgumentParser()
p.add_argument("--task", default=ROOT / "tasks" / "hello_task.json")
p.add_argument("--workspace", default=ROOT / "workspace")
p.add_argument("--llm", choices=["mock", "openai"], default="mock")
p.add_argument("--sandbox", choices=["auto", "docker", "local"], default="auto")
p.add_argument("--approval", choices=["prompt", "deny", "allow"], default="deny")
p.add_argument("--max-steps", type=int, default=20)
p.add_argument("--max-tokens", type=int, default=50_000)
p.add_argument("--resume", action="store_true")
a = p.parse_args()

task = json.loads(Path(a.task).read_text())
h = Harness(build_llm(a.llm), task, Path(a.workspace), ROOT / "skills",
            Budget(max_steps=a.max_steps, max_tokens=a.max_tokens),
            sandbox_mode=a.sandbox, approval=a.approval)
state = h.run(resume=a.resume)
raise SystemExit(0 if state["status"] == "succeeded" else 1)
