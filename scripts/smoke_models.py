"""Quick check that every model can call our tools. Run with: python -m scripts.smoke_models"""

import asyncio
import os

import openai
import weave
from agents.exceptions import AgentsException
from dotenv import load_dotenv

from wayline.config import MODELS
from wayline.run import run_turn

# (entry_agent, message, tool that must be called for the check to pass)
CHECKS = [
    ("concierge", "Find me a flight from EWR to LIS on December 1", "search_flights"),
    ("rebooking", "Look up booking WL-1001 and tell me the change fee", "get_booking"),
]
COLUMNS = [
    "key", "model", "check a", "check b",
    "latency_s", "input_tokens", "output_tokens", "cost_usd",
]


async def run_check(key: str, entry_agent: str, message: str, tool: str) -> tuple[str, dict]:
    """Run one check. Return ("pass" / "fail" / an error message, the turn's metrics)."""
    try:
        turn = await run_turn(
            message, concierge_model=key, rebooking_model=key, entry_agent=entry_agent
        )
    except (openai.OpenAIError, AgentsException) as error:
        # Expected failures: the endpoint rejects the request (bad key, unknown model,
        # unsupported tool calling, rate limit, network), or the model's output breaks
        # the agent loop (bad tool-call JSON, too many turns). Shown in the row so the
        # other models still run.
        return f"ERROR {type(error).__name__}: {str(error)[:80]}", {}
    return ("pass" if tool in turn["tools_called"] else "fail"), turn


async def smoke_model(key: str) -> list[str]:
    """Run both checks for one model and return its table row."""
    results = [await run_check(key, *check) for check in CHECKS]
    turns = [turn for _, turn in results]
    total = {
        field: sum(turn.get(field, 0) for turn in turns)
        for field in ("latency_s", "input_tokens", "output_tokens", "cost_usd")
    }
    return [
        key,
        MODELS[key]["model"],
        results[0][0],
        results[1][0],
        f"{total['latency_s']:.2f}",
        str(total["input_tokens"]),
        str(total["output_tokens"]),
        f"{total['cost_usd']:.6f}",
    ]


def print_table(rows: list[list[str]]) -> None:
    widths = [max(len(row[i]) for row in [COLUMNS] + rows) for i in range(len(COLUMNS))]
    for row in [COLUMNS, ["-" * width for width in widths]] + rows:
        print("  ".join(cell.ljust(width) for cell, width in zip(row, widths)))


async def main() -> None:
    rows = []
    for key in MODELS:
        if key == "frontier" and not os.environ.get("ANTHROPIC_API_KEY"):
            print("Skipping frontier: ANTHROPIC_API_KEY is not set.")
            continue
        rows.append(await smoke_model(key))
    print_table(rows)


if __name__ == "__main__":
    load_dotenv()
    weave.init(os.environ["FORGE_PROJECT"])
    asyncio.run(main())
