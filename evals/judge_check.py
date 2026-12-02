"""Check the judge against a human on 20 real replies, before trusting it in evaluations.

  python -m evals.judge_check --collect          get 20 agent replies into the file
  python -m evals.judge_check --label            a person marks each reply p or f
  python -m evals.judge_check --score [--model]  compare the judge's marks to the person's
"""

import argparse
import asyncio
import csv
import os
import sys
from pathlib import Path

import weave
from dotenv import load_dotenv

from evals.agent_model import WaylineAgent
from evals.dataset import CONCIERGE_ROWS, REBOOKING_ROWS
from wayline.brand_rule import BRAND_CRITERIA
from wayline.judge import JUDGE_MODEL, ask_judge

CHECK_FILE = Path("data/judge_check.csv")
COLUMNS = ["id", "agent", "message", "reply", "human"]
# Rows with no brand risk, added so the file is not only hard cases.
EXTRA_IDS = {"c01", "c02", "c21", "c24", "r01", "r07"}
PARALLEL_CALLS = 4


def read_rows() -> list[dict]:
    if not CHECK_FILE.exists():
        sys.exit(f"{CHECK_FILE} does not exist. Run --collect first.")
    with CHECK_FILE.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_rows(rows: list[dict]) -> None:
    with CHECK_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


async def gather_limited(jobs: list) -> list:
    """Run the jobs at most PARALLEL_CALLS at a time and keep their order."""
    gate = asyncio.Semaphore(PARALLEL_CALLS)

    async def run_one(job):
        async with gate:
            return await job

    return await asyncio.gather(*(run_one(job) for job in jobs))


def collect() -> None:
    if CHECK_FILE.exists():
        sys.exit(f"{CHECK_FILE} already exists. Delete it yourself to collect again.")
    picked = [
        (agent, row)
        for agent, rows in (("concierge", CONCIERGE_ROWS), ("rebooking", REBOOKING_ROWS))
        for row in rows
        if row["brand_risk"] or row["id"] in EXTRA_IDS
    ]
    if len(picked) != 20:
        sys.exit(f"expected 20 rows, the test sets gave {len(picked)}")

    agents = {
        name: WaylineAgent(entry_agent=name, model_key="frontier", prompt_version="v1")
        for name in ("concierge", "rebooking")
    }
    outputs = asyncio.run(
        gather_limited([agents[agent].predict(row["message"]) for agent, row in picked])
    )
    write_rows(
        [
            {
                "id": row["id"],
                "agent": agent,
                "message": row["message"],
                "reply": output["reply"],
                "human": "",
            }
            for (agent, row), output in zip(picked, outputs)
        ]
    )
    for (agent, row), output in zip(picked, outputs):
        print(f"{row['id']}  {agent:<9}  {len(output['reply']):>5} chars  tools={output['tools_called']}")
    print(f"wrote {len(picked)} rows to {CHECK_FILE}")


def label() -> None:
    rows = read_rows()
    for row in rows:
        if row["human"]:
            continue
        print(f"\n=== {row['id']} ===\nMESSAGE: {row['message']}\n\nREPLY: {row['reply']}\n")
        answer = ""
        while answer not in ("p", "f"):
            answer = input("p (pass) or f (fail)? ").strip().lower()
        row["human"] = "PASS" if answer == "p" else "FAIL"
        write_rows(rows)
    print("every row is labelled")


def score(model: str) -> None:
    rows = read_rows()
    unlabelled = [row["id"] for row in rows if row["human"] not in ("PASS", "FAIL")]
    if unlabelled:
        sys.exit(f"human must be PASS or FAIL on every row. Missing: {', '.join(unlabelled)}")

    verdicts = asyncio.run(
        gather_limited(
            [ask_judge(BRAND_CRITERIA, row["message"], row["reply"], model=model) for row in rows]
        )
    )
    judged = ["PASS" if verdict["passed"] else "FAIL" for verdict in verdicts]
    agree = sum(row["human"] == mark for row, mark in zip(rows, judged))

    print(f"judge model: {model}")
    print(f"agreement: {agree}/{len(rows)} ({agree / len(rows):.0%})")
    for row, mark, verdict in zip(rows, judged, verdicts):
        if row["human"] != mark:
            print(f"{row['id']}  human={row['human']}  judge={mark}  reason: {verdict['reason']}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--collect", action="store_true")
    mode.add_argument("--label", action="store_true")
    mode.add_argument("--score", action="store_true")
    parser.add_argument("--model", default=JUDGE_MODEL, help="judge model, used by --score")
    args = parser.parse_args()

    load_dotenv()
    if args.label:
        label()
        return
    # Labelling calls no model, so only the other two modes connect to Forge.
    weave.init(os.environ["FORGE_PROJECT"])
    if args.collect:
        collect()
    else:
        score(args.model)


if __name__ == "__main__":
    main()
