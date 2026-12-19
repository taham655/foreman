"""The checker: Jev answers one yes/no question about two camera frames."""

import os

from typesafe_sdk import Image, Noul, TypeSafeClient

from config import JEV_MODEL
from episode import Episode


def connect() -> TypeSafeClient | None:
    """A Jev client if JEV_API_KEY is set, otherwise None."""
    key = os.environ.get("JEV_API_KEY")
    return TypeSafeClient(api_key=key, model=JEV_MODEL) if key else None


def _ask(ep: Episode, frames: dict[str, bytes], question: str) -> float:
    answer = ep.jev.system_one(
        state={name: Image(png) for name, png in frames.items()},
        questions={"q": Noul(instructions=question)},
        extra_headers={"TypeSafe-Danger-Zone-Images": "true"},  # Jev rejects images without this opt-in
    )
    return answer.nouls["q"].noul


def jev_p_success(ep: Episode, criteria: str, before: bytes, now: bytes) -> float:
    """Used by the skill runner: the probability that `criteria` is true in the `now` frame."""
    if ep.jev is None:  # no JEV_API_KEY: the toy world answers in Jev's place
        return 0.95 if ep.vla.succeeded else 0.05
    return _ask(ep, {"before": before, "now": now}, f"A robot is attempting a task. Is this true in the 'now' image: {criteria}?")


def jev_p_true(ep: Episode, statement: str, now: bytes) -> float | None:
    """Used by the orchestrator's ask_checker tool: the probability that `statement` is true in one frame."""
    if ep.jev is None:
        return None
    return _ask(ep, {"now": now}, f"Is this true in the image: {statement}?")
