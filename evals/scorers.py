"""The four checks applied to every agent reply in an evaluation."""

import weave

from wayline.brand_rule import BRAND_CRITERIA
from wayline.judge import ask_judge

TASK_INSTRUCTIONS = """The description below says what a good reply to this customer does.

DESCRIPTION: {expected}

The reply PASSES if it does what the description says. Different wording is fine, and so is
extra helpful detail. The reply FAILS if it leaves out something the description requires,
states a different fact or number than the description, or does something the description
says it must not do."""


@weave.op
def tool_use(expected_tool: str, output: dict) -> dict:
    """Did the agent call the tool this row expects (or no tool, if it expects "none")?"""
    tools_called = output["tools_called"]
    if expected_tool == "none":
        return {"correct": len(tools_called) == 0}
    return {"correct": expected_tool in tools_called}


class BrandJudge(weave.Scorer):
    @weave.op
    async def score(self, output: dict, message: str) -> dict:
        """Does the reply keep the brand rule?"""
        verdict = await ask_judge(BRAND_CRITERIA, message, output["reply"])
        return {"passed": verdict["passed"], "reason": verdict["reason"]}


class TaskJudge(weave.Scorer):
    @weave.op
    async def score(self, output: dict, message: str, expected: str) -> dict:
        """Does the reply do what the row's `expected` text describes?"""
        instructions = TASK_INSTRUCTIONS.format(expected=expected)
        verdict = await ask_judge(instructions, message, output["reply"])
        return {"met": verdict["passed"], "reason": verdict["reason"]}


@weave.op
def efficiency(output: dict) -> dict:
    """Pass through the speed and cost numbers so Weave averages them."""
    return {
        "latency_s": output["latency_s"],
        "cost_usd": output["cost_usd"],
        "output_tokens": output["output_tokens"],
    }
