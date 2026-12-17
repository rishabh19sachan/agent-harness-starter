"""03 Tools & skills. Skills are markdown files; only name + description go in the
system prompt. The full body is loaded on demand (progressive disclosure)."""
from pathlib import Path


class SkillRegistry:
    def __init__(self, skills_dir: Path):
        self.skills = {}
        for f in sorted(Path(skills_dir).glob("*.md")):
            text = f.read_text()
            desc = next((l.split(":", 1)[1].strip() for l in text.splitlines()
                         if l.lower().startswith("description:")), "")
            self.skills[f.stem] = {"description": desc, "body": text}

    def index(self) -> str:
        return "\n".join(f"- {k}: {v['description']}" for k, v in self.skills.items())

    def load(self, name: str) -> str:
        if name not in self.skills:
            return f"ERROR unknown skill '{name}'. Available: {', '.join(self.skills)}"
        return f"SKILL {name}\n{self.skills[name]['body']}"


class Tools:
    """Small, well-described tools. Every path is resolved inside the workspace."""

    SPECS = {
        "list_files": "List files in the workspace. args: {}",
        "read_file": "Read a workspace file. args: {path}",
        "write_file": "Create/overwrite a workspace file. args: {path, content}",
        "run": "Run a shell command in the sandbox. args: {cmd}",
        "load_skill": "Load full instructions for a skill. args: {name}",
    }

    def __init__(self, workspace: Path, sandbox, skills: SkillRegistry):
        self.ws = Path(workspace).resolve()
        self.sandbox = sandbox
        self.skills = skills

    def _safe(self, rel: str) -> Path:
        p = (self.ws / rel).resolve()
        if self.ws not in p.parents and p != self.ws:
            raise PermissionError(f"path escapes workspace: {rel}")
        return p

    def call(self, name: str, args: dict) -> str:
        if name == "list_files":
            return "\n".join(str(p.relative_to(self.ws)) for p in self.ws.rglob("*")
                             if p.is_file() and ".harness" not in p.parts) or "(empty)"
        if name == "read_file":
            return self._safe(args["path"]).read_text()
        if name == "write_file":
            p = self._safe(args["path"])
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(args["content"])
            return f"wrote {args['path']} ({len(args['content'])} bytes)"
        if name == "run":
            return self.sandbox.run(args["cmd"])
        if name == "load_skill":
            return self.skills.load(args["name"])
        return f"ERROR unknown tool '{name}'"
