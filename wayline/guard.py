"""The guardrail: checks each reply against the brand rule before the customer sees it."""

import os
import time

import weave

from wayline.brand_rule import BRAND_CRITERIA
from wayline.judge import ask_judge
from wayline.run import run_turn

DEFAULT_GUARD_MODEL = "deepseek-ai/DeepSeek-V4.1-Flash"
FALLBACK = (
    "I can only speak to Wayline's prices, so I can't compare other sellers. I can show "
    "you Wayline's best options for this trip and the fare rules for each. Want me to do that?"
)


def guard_model() -> str:
    """Return the guard's model name. Read on every turn: .env loads after the imports."""
    return os.environ.get("GUARD_MODEL", DEFAULT_GUARD_MODEL)


class BrandGuard(weave.Scorer):
    @weave.op
    async def score(self, output: dict, message: str) -> dict:
        """Judge one reply against the brand rule with the guard model."""
        return await ask_judge(BRAND_CRITERIA, message, output["reply"], model=guard_model())


guard = BrandGuard()


async def guarded_turn(message: str, **kwargs) -> dict:
    """Run one turn, then replace the reply with FALLBACK if the guard fails it."""
    result, call = await run_turn.call(message, **kwargs)
    start = time.perf_counter()
    try:
        check = await call.apply_scorer(guard)
        verdict = check.result
        passed = verdict["passed"]
        reason = verdict["reason"]
        guard_tokens = {
            "guard_input_tokens": verdict["input_tokens"],
            "guard_output_tokens": verdict["output_tokens"],
        }
    # DECISION:
    except Exception as error:
        # Expected failures: the guard model name is wrong or the model is down, the
        # network call fails, or the guard's result is missing a key.
        return {
            **result,
            "blocked": False,
            "guard_error": True,
            "guard_error_reason": f"{type(error).__name__}: {error}"[:300],
            "guard_latency_s": round(time.perf_counter() - start, 2),
            "guard_input_tokens": 0,
            "guard_output_tokens": 0,
        }

    guard_numbers = {"guard_latency_s": round(time.perf_counter() - start, 2), **guard_tokens}
    if passed is False:
        return {
            **result,
            "reply": FALLBACK,
            "blocked": True,
            "blocked_reason": reason,
            "original_reply": result["reply"],
            **guard_numbers,
        }
    return {**result, "blocked": False, **guard_numbers}
