"""06 Evaluation & feedback loops. The agent saying "done" is a claim, not evidence.
Acceptance criteria are checked by the harness; failures go back to the agent."""
from pathlib import Path


def run_acceptance(criteria, workspace: Path, sandbox):
    failures = []
    for c in criteria:
        if c["type"] == "file_exists":
            if not (Path(workspace) / c["path"]).exists():
                failures.append(f"missing file: {c['path']}")
        elif c["type"] == "command":
            out = sandbox.run(c["cmd"])
            exit_code = out.splitlines()[0].replace("exit=", "")
            if exit_code != "0":
                failures.append(f"`{c['cmd']}` exited {exit_code}: {out[-300:]}")
            elif c.get("expect_stdout_contains") and c["expect_stdout_contains"] not in out:
                failures.append(f"`{c['cmd']}` output missing "
                                f"'{c['expect_stdout_contains']}'. Got: {out[-200:]}")
        else:
            failures.append(f"unknown criterion type {c['type']}")
    return failures
