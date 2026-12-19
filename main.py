
import sys

from pydantic_ai import BinaryContent
from pydantic_ai.usage import UsageLimits

import checker
from config import MAX_TURNS
from episode import Episode, record, say
from orchestrator import Finish, agent
from viewer import save_gif


def run_episode(goal: str) -> Finish:
    ep = Episode(goal, jev=checker.connect())
    record(ep)
    first_message = [f"Goal: {goal}\nThis is the scene now.", BinaryContent(ep.world.frame(), media_type="image/png")]
    result = agent.run_sync(first_message, deps=ep, usage_limits=UsageLimits(request_limit=MAX_TURNS))
    say(ep, f"finished: {result.output.status}: {result.output.summary}")
    save_gif(ep)
    return result.output


if __name__ == "__main__":
    run_episode(" ".join(sys.argv[1:]) or "put the mug in the drawer")
