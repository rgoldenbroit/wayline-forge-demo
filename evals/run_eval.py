"""Run one evaluation: one agent, one model, one prompt version, against its test set.

Example: WEAVE_PARALLELISM=4 python -m evals.run_eval --agent rebooking --model frontier
"""

import argparse
import asyncio
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import weave
from dotenv import load_dotenv

from evals.agent_model import WaylineAgent
from evals.scorers import BrandJudge, TaskJudge, efficiency, tool_use
from wayline.config import MODELS
from wayline.judge import JUDGE_MODEL
from wayline.prompts import PROMPTS

RESULTS_FILE = Path("results/runs.jsonl")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", required=True, choices=["concierge", "rebooking"])
    parser.add_argument("--model", required=True, choices=list(MODELS))
    parser.add_argument("--prompt", default="v1", choices=list(PROMPTS))
    args = parser.parse_args()

    load_dotenv()
    if args.model == "frontier" and not os.environ.get("ANTHROPIC_API_KEY"):
        forge_only = [k for k, spec in MODELS.items() if spec["api_key_env"] == "WANDB_API_KEY"]
        sys.exit(
            "--model frontier needs ANTHROPIC_API_KEY in .env. "
            f"These models run with a Forge key alone: {', '.join(forge_only)}"
        )
    weave.init(os.environ["FORGE_PROJECT"])

    dataset = weave.ref(f"wayline-{args.agent}-set").get()
    model = WaylineAgent(
        entry_agent=args.agent, model_key=args.model, prompt_version=args.prompt
    )
    evaluation = weave.Evaluation(
        dataset=dataset,
        scorers=[tool_use, BrandJudge(), TaskJudge(), efficiency],
        evaluation_name=f"wayline-{args.agent}",
    )

    start = time.perf_counter()
    summary = asyncio.run(
        evaluation.evaluate(
            model,
            __weave={"display_name": f"{args.agent}-{args.model}-{args.prompt}"},
        )
    )
    elapsed_s = round(time.perf_counter() - start, 1)

    print(json.dumps(summary, indent=2))
    print(f"elapsed_s: {elapsed_s}")

    RESULTS_FILE.parent.mkdir(exist_ok=True)
    record = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "agent": args.agent,
        "model": args.model,
        "prompt": args.prompt,
        "elapsed_s": elapsed_s,
        "judge_model": JUDGE_MODEL,
        "summary": summary,
    }
    with RESULTS_FILE.open("a") as f:
        f.write(json.dumps(record) + "\n")
    print(f"appended to {RESULTS_FILE}")


if __name__ == "__main__":
    main()
