"""02 Context management: compaction + progressive disclosure."""
from .llm import approx_tokens


class ContextManager:
    def __init__(self, max_context_tokens=6000, keep_last=6):
        self.max_context_tokens = max_context_tokens
        self.keep_last = keep_last
        self.compactions = 0

    def size(self, messages):
        return sum(approx_tokens(m["content"]) for m in messages)

    def compact(self, messages):
        """Keep system + last N turns; fold the middle into one summary message.
        Swap `_summarize` for an LLM call in production."""
        if self.size(messages) <= self.max_context_tokens or len(messages) <= self.keep_last + 1:
            return messages
        system, middle, tail = messages[0], messages[1:-self.keep_last], messages[-self.keep_last:]
        self.compactions += 1
        summary = {"role": "user", "content": "[COMPACTED HISTORY]\n" + self._summarize(middle)}
        return [system, summary, *tail]

    @staticmethod
    def _summarize(msgs):
        lines = []
        for m in msgs:
            first = m["content"].strip().splitlines()[0] if m["content"].strip() else ""
            lines.append(f"- {m['role']}: {first[:160]}")
        return "\n".join(lines)
