"""Wraps one agent setup (which agent, which model, which prompt) so Weave can test it."""

import uuid

import weave

from wayline.run import run_turn


class WaylineAgent(weave.Model):
    entry_agent: str
    model_key: str
    prompt_version: str

    @weave.op
    async def predict(self, message: str) -> dict:
        """Run one customer message as a fresh conversation and return the turn's numbers."""
        result = await run_turn(
            message,
            group_id=str(uuid.uuid4()),
            concierge_model=self.model_key,
            rebooking_model=self.model_key,
            prompt_version=self.prompt_version,
            entry_agent=self.entry_agent,
        )
        return {key: value for key, value in result.items() if key != "history"}
