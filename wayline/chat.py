"""Terminal chat with the Wayline agents. Run with: python -m wayline.chat"""

import argparse
import asyncio
import os
import sys
import uuid

import weave
from dotenv import load_dotenv

from wayline.config import MODELS
from wayline.guard import guarded_turn
from wayline.prompts import PROMPTS
from wayline.run import run_turn


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Chat with the Wayline concierge.")
    parser.add_argument("--concierge", default="frontier", choices=sorted(MODELS))
    parser.add_argument("--rebooking", default="frontier", choices=sorted(MODELS))
    parser.add_argument("--prompt", default="v1", choices=sorted(PROMPTS))
    parser.add_argument(
        "--guard", action="store_true", help="check each reply against the brand rule"
    )
    return parser.parse_args()


def check_keys(args: argparse.Namespace) -> None:
    """Exit with a clear message if a chosen model's API key is not set."""
    for key in (args.concierge, args.rebooking):
        variable = MODELS[key]["api_key_env"]
        if not os.environ.get(variable):
            sys.exit(
                f"{variable} is not set, and the '{key}' model needs it. Add it to .env, "
                "or run with a Forge key alone: --concierge large --rebooking large"
            )


async def chat(args: argparse.Namespace) -> None:
    group_id = str(uuid.uuid4())
    print(f"group_id: {group_id}")
    print("Type a message. Type 'quit' or press Ctrl-D to stop.\n")

    history: list = []
    agent = "concierge"
    while True:
        try:
            message = input("you> ").strip()
        except EOFError:
            # Expected when input ends: Ctrl-D, or the end of piped-in text.
            print()
            break
        if message.lower() in {"quit", "exit"}:
            break
        if not message:
            continue

        take_turn = guarded_turn if args.guard else run_turn
        turn = await take_turn(
            message,
            history=history,
            group_id=group_id,
            concierge_model=args.concierge,
            rebooking_model=args.rebooking,
            prompt_version=args.prompt,
            entry_agent=agent,
        )
        history = turn["history"]
        # The next message goes to whichever agent ended this turn, so a customer
        # who was handed to rebooking keeps talking to rebooking.
        agent = turn["last_agent"]

        guard_note = ""
        if turn.get("guard_error"):
            guard_note = " | GUARD ERROR"
        elif args.guard:
            guard_note = (
                f" | guard={turn['guard_latency_s']:.2f}s, "
                f"{turn['guard_input_tokens']} in, {turn['guard_output_tokens']} out"
            )

        print(f"\n{turn['last_agent']}> {turn['reply']}")
        print(
            f"[last_agent={turn['last_agent']} | tools_called={turn['tools_called']} | "
            f"tokens={turn['input_tokens']} in, {turn['output_tokens']} out | "
            f"cost=${turn['cost_usd']:.4f} | latency={turn['latency_s']:.2f}s"
            f"{guard_note}]"
        )
        if turn.get("blocked"):
            print(f"blocked: {turn['blocked_reason']}")
        print()


def main() -> None:
    args = parse_args()
    load_dotenv()
    check_keys(args)
    weave.init(os.environ["FORGE_PROJECT"])
    asyncio.run(chat(args))


if __name__ == "__main__":
    main()
