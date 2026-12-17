# agent-harness-starter

A small agent harness in plain Python. No frameworks, no pip installs.

I work on on-prem AI agent platforms, and most of the problems I hit are not the model. They are
everything around it: the agent says "done" when it isn't, a command touches something it shouldn't,
a run burns tokens in a loop, the model returns slightly broken JSON. I built this to have one small
place where all of that is handled, and where I can show it to people.

The idea: **AI agent = LLM + harness**. Keep the model, improve the harness, get a better agent.

![architecture](docs/architecture.png)

## What's in it

| # | Part | File | What it does |
|---|------|------|--------------|
| 01 | Loop | `harness/loop.py` | Step, token and time budgets. Stops after 3 errors in a row |
| 02 | Context | `harness/context.py` | Compacts old history past a size limit. Skills listed by name only |
| 03 | Tools and skills | `harness/tools.py`, `skills/` | Small tools. Skill text is loaded only when the agent asks for it |
| 04 | Sandbox | `harness/sandbox.py` | Every command runs in a new Docker container: no network, read-only root, CPU/mem/PID limits |
| 05 | Checkpoints | `harness/memory.py` | State saved after every step. `--resume` continues after a crash |
| 06 | Evals | `harness/evals.py` | The harness runs the acceptance checks itself. Failures go back to the agent |
| 07 | Safety | `harness/guardrails.py` | Tool allowlist, workspace-only paths, approval for risky commands, audit log |
| 08 | Observability | `harness/observability.py` | One trace line per step: tokens, latency, errors, cost |

## Prerequisites

- Python 3.10+
- Docker, plus `docker pull python:3.12-slim`, and your user in the `docker` group (for the sandbox)
- An OpenAI-compatible endpoint for a real model. I used **Ollama**. vLLM, NIM, LiteLLM or OpenAI work too
- A model pulled, e.g. `ollama pull nemotron-3.5-lightning:30b`

No Docker or model? The offline demo still runs with `--sandbox local` (no isolation, demo only).

Settings for the real model:

| Variable | Default | Example |
|----------|---------|---------|
| `LLM_BASE_URL` | `http://localhost:11434/v1` | `http://localhost:4000/v1` (LiteLLM) |
| `LLM_MODEL` | `llama3.1` | `nemotron-3.5-lightning:30b` |
| `LLM_API_KEY` | `none` | your gateway key |
| `LLM_JSON_MODE` | `1` | `0` if your endpoint rejects `response_format` |

## Run it

```bash
git clone https://github.com/rishabh19sachan/agent-harness-starter.git
cd agent-harness-starter

# offline demo with a mock model
python3 main.py --sandbox local

# everything: unit tests, docker sandbox, isolation check, real model
./scripts/verify.sh

# real model, ask me before risky commands
export LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=nemotron-3.5-lightning:30b LLM_API_KEY=none
python3 main.py --llm openai --sandbox docker --approval prompt

# continue a run that was killed
python3 main.py --llm openai --sandbox docker --resume
```

The mock model is written to make a mistake on purpose. It writes `hello harnes`, says it's done,
and the eval catches it:

```
  step  3 | run         |     0ms | tokens=1116      <- rm -rf blocked
  -> agent claimed done, eval FAILED: output missing 'hello harness'. Got: hello harnes
  step  4 | finish      |   285ms | tokens=1605
  step  5 | write_file  |     0ms | tokens=2158      <- fixed from the eval feedback
  step  6 | finish      |   278ms | tokens=2740
status=succeeded
```

Each run writes `workspace/.harness/`: `state.json`, `traces.jsonl`, `audit.jsonl`, `PROGRESS.md`.

## Tested on

- NVIDIA GB10 (aarch64), Lenovo ThinkStation PGX
- Python 3.12.3, Docker, `python:3.12-slim`
- Ollama with `nemotron-3.5-lightning:30b`

One thing I hit while testing: with the same model, task and code, one run passed and the next
failed three times in a row. Nemotron had closed its JSON with `}]}`. The fix went into the harness
(`parse_action` in `loop.py` now repairs stray brackets and logs `output_repaired`), not the model.

## Your own task

```json
{
  "goal": "Create app.py with a function add(a, b) and print add(2, 3)",
  "acceptance": [
    {"type": "file_exists", "path": "app.py"},
    {"type": "command", "cmd": "python3 app.py", "expect_stdout_contains": "5"}
  ]
}
```

```bash
python3 main.py --task tasks/my_task.json --llm openai --sandbox docker
```

## Not done yet

- Compaction is truncation-based. Should be an LLM summary
- No automated test for compaction and resume
- Injection screening is a regex tripwire. The real protection is the sandbox and the approval gate
- Token budgets are per run. In a real setup I'd enforce them at the gateway (LiteLLM) per user

## References

- Krish Naik, *What is Harness Engineering? The 8 Components Behind Every Reliable AI Agent* (YouTube)
- Anthropic Engineering, *Effective harnesses for long-running agents*

MIT License
