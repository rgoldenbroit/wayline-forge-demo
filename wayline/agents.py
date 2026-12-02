"""Builds the two agents: the concierge, and the rebooking agent it can hand off to."""

from agents import Agent

from wayline.config import get_model
from wayline.prompts import PROMPTS
from wayline.tools import get_booking, get_fare_rules, rebook_flight, search_flights


def build_agents(
    concierge_model: str = "frontier",
    rebooking_model: str = "frontier",
    prompt_version: str = "v1",
) -> tuple[Agent, Agent]:
    """Return (concierge, rebooking). Model arguments are keys into config.MODELS."""
    prompts = PROMPTS[prompt_version]
    rebooking = Agent(
        name="rebooking",
        instructions=prompts["rebooking"],
        model=get_model(rebooking_model),
        tools=[get_booking, search_flights, rebook_flight],
        handoff_description="Changes an existing booking to a different flight.",
    )
    concierge = Agent(
        name="concierge",
        instructions=prompts["concierge"],
        model=get_model(concierge_model),
        tools=[search_flights, get_fare_rules],
        handoffs=[rebooking],
    )
    return concierge, rebooking
