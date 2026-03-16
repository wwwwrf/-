"""Base AI Agent using Claude Opus 4.6 with adaptive thinking."""

import os
import anthropic
from typing import Optional


class BaseAgent:
    """Base class for all AI financial agents."""

    def __init__(self, name: str, system_prompt: str):
        self.name = name
        self.system_prompt = system_prompt
        self.client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY", ""))
        self.model = "claude-opus-4-6"

    def _call(self, prompt: str, max_tokens: int = 4096, use_thinking: bool = True) -> str:
        """Call Claude with adaptive thinking and streaming."""
        kwargs = {
            "model": self.model,
            "max_tokens": max_tokens,
            "system": self.system_prompt,
            "messages": [{"role": "user", "content": prompt}],
        }
        if use_thinking:
            kwargs["thinking"] = {"type": "adaptive"}

        try:
            with self.client.messages.stream(**kwargs) as stream:
                return stream.get_final_message().content[-1].text
        except Exception as e:
            # Fallback without thinking
            try:
                kwargs.pop("thinking", None)
                response = self.client.messages.create(**kwargs)
                for block in response.content:
                    if block.type == "text":
                        return block.text
            except Exception as e2:
                return f"[Agent Error: {str(e2)}]"
        return ""
