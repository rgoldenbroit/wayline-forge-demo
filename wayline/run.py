"""Runs one customer turn and returns the reply plus the numbers we track."""

import time
import uuid

import weave
from agents import HandoffCallItem, RunConfig, Runner, ToolCallItem

from wayline.agents import build_agents
from wayline.config import cost_usd


@weave.op
async def run_turn(
    message: str,
    history: list | None = None,
    group_id: str | None = None,
    concierge_model: str = "frontier",
    rebooking_model: str = "frontier",
    prompt_version: str = "v1",
    entry_agent: str = "concierge",
) -> dict:
    """Send one customer message to `entry_agent` and return the reply and metrics."""
    concierge, rebooking = build_agents(concierge_model, rebooking_model, prompt_version)
    agents_by_name = {"concierge": concierge, "rebooking": rebooking}
    model_by_agent = {"concierge": concierge_model, "rebooking": rebooking_model}
    group_id = group_id or str(uuid.uuid4())

    turn_input = (history or []) + [{"role": "user", "content": message}]
    start = time.perf_counter()
    result = await Runner.run(
        agents_by_name[entry_agent],
        turn_input,
        run_config=RunConfig(group_id=group_id),
    )
    latency_s = time.perf_counter() - start

    tools_called = [
        item.raw_item.name
        for item in result.new_items
        if isinstance(item, (ToolCallItem, HandoffCallItem))
    ]
    usage = result.context_wrapper.usage
    last_agent = result.last_agent.name
    return {
        "reply": result.final_output,
        "last_agent": last_agent,
        "tools_called": tools_called,
        "history": result.to_input_list(),
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
        "requests": usage.requests,
        "latency_s": round(latency_s, 2),
        # Cost uses the model of the agent that ended the turn. If a handoff crossed
        # two differently priced models, the first agent's tokens are priced at the
        # last agent's rate, so this is an approximation.
        "cost_usd": cost_usd(
            model_by_agent[last_agent], usage.input_tokens, usage.output_tokens
        ),
        "group_id": group_id,
    }
