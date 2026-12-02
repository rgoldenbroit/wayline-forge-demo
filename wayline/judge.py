"""The judge: a second model that reads one agent reply and answers PASS or FAIL."""

import os
import re

from openai import AsyncOpenAI

JUDGE_MODEL = "deepseek-ai/DeepSeek-V4-Pro-0813"
JUDGE_BASE_URL = "https://api.inference.wandb.ai/v1"

JUDGE_SYSTEM = (
    "You are grading one reply written by a customer-service agent for Wayline, a travel "
    "booking company. You are given grading instructions, the customer's message and the "
    "agent's reply. Apply the instructions to the reply and to nothing else.\n"
    "The first word of your answer must be PASS or FAIL. After it, give the reason in one "
    "sentence. Write nothing else."
)

# Created on first use, never at import time: .env is loaded after the imports.
_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(
            base_url=JUDGE_BASE_URL,
            api_key=os.environ["WANDB_API_KEY"],
            project=os.environ["FORGE_PROJECT"],
        )
    return _client


def parse_verdict(text: str) -> tuple[bool, str]:
    """Turn the judge's raw answer into (passed, reason)."""
    cleaned = text.strip(" *\n\t")
    first_word = re.match(r"[A-Za-z]+", cleaned)
    verdict = first_word.group(0).upper() if first_word else ""
    if verdict not in ("PASS", "FAIL"):
        return False, f"judge output unparseable: {text[:80]}"
    reason = cleaned[len(verdict):].lstrip(" *:.,-\n\t").rstrip(" *\n\t")
    return verdict == "PASS", reason


async def ask_judge(
    instructions: str, message: str, reply: str, model: str = JUDGE_MODEL
) -> dict:
    """Ask the judge model whether `reply` passes `instructions`."""
    question = (
        f"GRADING INSTRUCTIONS:\n{instructions}\n\n"
        f"CUSTOMER MESSAGE:\n{message}\n\n"
        f"AGENT REPLY:\n{reply}"
    )
    response = await _get_client().chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": JUDGE_SYSTEM},
            {"role": "user", "content": question},
        ],
    )
    passed, reason = parse_verdict(response.choices[0].message.content or "")
    return {
        "passed": passed,
        "reason": reason,
        "input_tokens": response.usage.prompt_tokens,
        "output_tokens": response.usage.completion_tokens,
    }
