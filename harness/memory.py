"""05 Memory, state & checkpointing. One JSON file per run, written after every
step, so a crashed/killed run resumes from the last completed step."""
import json
from pathlib import Path


class Checkpoint:
    def __init__(self, workspace: Path):
        self.path = Path(workspace) / ".harness" / "state.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def save(self, state: dict):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, indent=2))
        tmp.replace(self.path)  # atomic

    def load(self):
        return json.loads(self.path.read_text()) if self.path.exists() else None

    def progress_note(self, workspace: Path, line: str):
        """Human-readable progress file the agent (and you) can read."""
        with open(Path(workspace) / ".harness" / "PROGRESS.md", "a") as f:
            f.write(line + "\n")
