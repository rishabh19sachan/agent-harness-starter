# agent-harness-starter

**AI Agent = LLM + Harness.** Same model, better harness → better agent.

A minimal, dependency-free (stdlib Python 3.10+) reference harness implementing the
8 components every production agent needs. Runs fully offline with a mock LLM, or
against any OpenAI-compatible endpoint (Ollama, vLLM, NVIDIA NIM, LiteLLM, OpenAI).

![architecture](docs/architecture.png)

## The 8 components → where they live

| # | Component | File | What it does here |
|---|-----------|------|-------------------|
| 01 | Execution loop | `harness/loop.py` | Step / token / wall-clock budgets, error-streak stop, eval-round cap |
| 02 | Context management | `harness/context.py` | Compacts history past a token threshold; skills disclosed progressively |
| 03 | Tools & skills | `harness/tools.py`, `skills/*.md` | Small typed tools; skill bodies loaded only on `load_skill` |
| 04 | Sandbox | `harness/sandbox.py` | Docker: `--network none`, read-only rootfs, CPU/mem/PID caps. Local fallback (not isolation) |
| 05 | Memory & checkpoints | `harness/memory.py` | Atomic `state.json` every step + `PROGRESS.md`; `--resume` after a crash |
| 06 | Evals & feedback | `harness/evals.py` | "finish" is a claim — acceptance criteria verify it, failures go back to the agent |
| 07 | Safety & security | `harness/guardrails.py` | Tool allowlist, workspace path jail, human approval for risky cmds, injection screening, audit log |
| 08 | Observability & cost | `harness/observability.py` | Per-step trace: tokens, latency, errors, cost |

## Quick start

```bash
git clone https://github.com/<you>/agent-harness-starter && cd agent-harness-starter

# 1. Offline demo - watch the agent claim "done", fail the eval, and fix itself
python3 main.py --sandbox local

# 2. Tests
python3 -m unittest discover -s tests -v

# 3. Real model (Ollama example) with docker sandbox + human approval
docker pull python:3.12-slim
export LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=llama3.1 LLM_API_KEY=none
python3 main.py --llm openai --sandbox docker --approval prompt

# 4. Kill it mid-run, then continue
python3 main.py --llm openai --resume
```

Expected offline output:

```
  step  1 | load_skill  | ...
  step  2 | write_file  | ...
  step  3 | run         | ...            <- rm -rf blocked by approval gate
  ↳ agent claimed done, eval FAILED: ['... output missing 'hello harness' ...']
  step  4 | finish      | ...
  step  5 | write_file  | ...            <- agent fixes it from eval feedback
  step  6 | finish      | ...
status=succeeded
```

Run artifacts land in `workspace/.harness/`: `state.json`, `traces.jsonl`, `audit.jsonl`, `PROGRESS.md`.

## Write your own task

```json
{
  "goal": "Build a FastAPI /health endpoint returning {\"status\":\"ok\"}",
  "acceptance": [
    {"type": "file_exists", "path": "app.py"},
    {"type": "command", "cmd": "python3 -c 'import app'", "expect_stdout_contains": ""}
  ]
}
```

`python3 main.py --task tasks/my_task.json --llm openai`

## Production notes

- Swap `ContextManager._summarize` for an LLM summarizer.
- Local sandbox mode is for demos only. Use docker, gVisor, Firecracker or an agent sandbox (e.g. NVIDIA OpenShell) for real work.
- Ship `traces.jsonl` to OpenTelemetry / Langfuse; enforce token budgets centrally at your LLM gateway (LiteLLM etc.), not only in-process.
- Regex injection screening is a tripwire, not a defense. Least privilege + sandbox + approval is the defense.

## Reference

- Anthropic Engineering — *Effective harnesses for long-running agents*
- Krish Naik — *What is Harness Engineering? The 8 Components Behind Every Reliable AI Agent*

MIT License
