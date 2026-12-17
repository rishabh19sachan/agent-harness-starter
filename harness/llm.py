"""LLM backends. The harness only needs `complete(messages) -> (text, usage)`.

- MockLLM: deterministic, offline. Deliberately makes a mistake first so you can
  watch the evaluation/feedback loop catch it.
- OpenAICompatLLM: any /v1/chat/completions endpoint (Ollama, vLLM, NIM, LiteLLM, OpenAI).
"""
import json
import os
import urllib.error
import urllib.request


def approx_tokens(text: str) -> int:
    return max(1, len(text) // 4)


class MockLLM:
    name = "mock"

    def complete(self, messages):
        last = messages[-1]["content"]
        history = " ".join(m["content"] for m in messages)

        if "EVAL FAILED" in last:
            action = {"thought": "Eval says output is wrong. Fix the typo.",
                      "action": "write_file",
                      "args": {"path": "hello.py", "content": 'print("hello harness")\n'}}
        elif "SKILL python-scripts" not in history:
            action = {"thought": "Load the relevant skill before writing code.",
                      "action": "load_skill", "args": {"name": "python-scripts"}}
        elif "wrote hello.py" not in history:
            # Intentional bug: the model *thinks* it is done.
            action = {"thought": "Write the script.", "action": "write_file",
                      "args": {"path": "hello.py", "content": 'print("hello harnes")\n'}}
        elif "rm -rf" not in history:
            action = {"thought": "Clean up (risky - should hit the approval gate).",
                      "action": "run", "args": {"cmd": "rm -rf /tmp/scratch"}}
        else:
            action = {"action": "finish", "summary": "Application successfully developed!"}

        text = json.dumps(action)
        usage = {"prompt_tokens": sum(approx_tokens(m["content"]) for m in messages),
                 "completion_tokens": approx_tokens(text)}
        return text, usage


class OpenAICompatLLM:
    def __init__(self, base_url=None, model=None, api_key=None, timeout=120):
        self.base_url = (base_url or os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")).rstrip("/")
        self.model = model or os.getenv("LLM_MODEL", "llama3.1")
        self.api_key = api_key or os.getenv("LLM_API_KEY", "none")
        self.timeout = timeout
        self.name = f"openai-compat:{self.model}"

        # Ask the server for JSON output (Ollama/vLLM/OpenAI support it). Auto-disabled if rejected.
        self.json_mode = os.getenv("LLM_JSON_MODE", "1") == "1"

    def complete(self, messages):
        try:
            return self._complete(messages)
        except RuntimeError as e:
            if self.json_mode and "HTTP 400" in str(e):
                self.json_mode = False  # endpoint doesn't support response_format
                return self._complete(messages)
            raise

    def _complete(self, messages):
        payload = {"model": self.model, "messages": messages, "temperature": 0.1}
        if self.json_mode:
            payload["response_format"] = {"type": "json_object"}
        body = json.dumps(payload).encode()
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions", data=body,
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self.api_key}"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                data = json.loads(r.read())
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:300]
            hint = " (check LLM_MODEL - list models with: curl $LLM_BASE_URL/models)" if e.code == 404 else ""
            raise RuntimeError(f"HTTP {e.code} from {self.base_url} model={self.model}: {detail}{hint}") from None
        except urllib.error.URLError as e:
            raise RuntimeError(f"cannot reach {self.base_url}: {e.reason}") from None
        text = data["choices"][0]["message"]["content"]
        usage = data.get("usage") or {
            "prompt_tokens": sum(approx_tokens(m["content"]) for m in messages),
            "completion_tokens": approx_tokens(text)}
        return text, usage


def build_llm(kind: str):
    return MockLLM() if kind == "mock" else OpenAICompatLLM()
