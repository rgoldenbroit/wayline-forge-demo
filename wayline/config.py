"""Model registry: where each model lives, which key it needs, and what it costs."""

import os

from agents import AsyncOpenAI, OpenAIChatCompletionsModel

# Prices are USD per million tokens, read on 2026-11-14 from
# https://coreweave.com/forge-pricing/inference-agents and
# https://platform.claude.com/docs/en/about-claude/pricing
MODELS: dict[str, dict] = {
    "small": {
        "base_url": "https://api.inference.wandb.ai/v1",
        "api_key_env": "WANDB_API_KEY",
        "project_env": "FORGE_PROJECT",
        "model": "openai/gpt-oss-20b",
        "input_price": 0.03,
        "output_price": 0.13,
    },
    "mid": {
        "base_url": "https://api.inference.wandb.ai/v1",
        "api_key_env": "WANDB_API_KEY",
        "project_env": "FORGE_PROJECT",
        "model": "google/gemma-4-26B-A4B-it",
        "input_price": 0.10,
        "output_price": 0.30,
    },
    "large": {
        "base_url": "https://api.inference.wandb.ai/v1",
        "api_key_env": "WANDB_API_KEY",
        "project_env": "FORGE_PROJECT",
        "model": "openai/gpt-oss-120b",
        "input_price": 0.03,
        "output_price": 0.17,
    },
    "frontier": {
        "base_url": "https://api.anthropic.com/v1/",
        "api_key_env": "ANTHROPIC_API_KEY",
        "model": "claude-sonnet-5-5",
        "input_price": 2.00,
        "output_price": 10.00,
    },
}

# One client per base_url, created on first use and reused after that.
_clients: dict[str, AsyncOpenAI] = {}


def get_model(key: str) -> OpenAIChatCompletionsModel:
    """Return a Chat Completions model for the MODELS entry named `key`."""
    spec = MODELS[key]
    base_url = spec["base_url"]
    if base_url not in _clients:
        # "project_env" is only set for models that bill usage to a Forge project.
        project_env = spec.get("project_env")
        _clients[base_url] = AsyncOpenAI(
            base_url=base_url,
            api_key=os.environ[spec["api_key_env"]],
            project=os.environ[project_env] if project_env else None,
        )
    return OpenAIChatCompletionsModel(model=spec["model"], openai_client=_clients[base_url])


def cost_usd(key: str, input_tokens: int, output_tokens: int) -> float:
    """Return the dollar cost of a call at the prices of the MODELS entry `key`."""
    spec = MODELS[key]
    return (
        input_tokens * spec["input_price"] + output_tokens * spec["output_price"]
    ) / 1_000_000
