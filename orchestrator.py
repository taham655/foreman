from typing import Literal

from pydantic import BaseModel
from pydantic_ai import Agent, BinaryContent, RunContext, ToolReturn

import skill_runner
from checker import jev_p_true
from config import MAX_HISTORY_FRAMES
from episode import Episode, record, say


class Step(BaseModel):
    id: int
    instruction: str
    status: Literal["pending", "done", "failed"] | None = None


class Finish(BaseModel):
    """End the episode: the goal is achieved, or you are stuck and need a human."""

    status: Literal["success", "needs_human"]
    summary: str


INSTRUCTIONS = """You control a robot arm through a VLA policy that can only do one short skill at a time.
Reach the user's goal by calling tools, one call per turn.

The VLA understands only these instructions:
- open the drawer
- close the drawer
- pick up the mug
- place the mug in the drawer

How to work:
- If the goal is a single skill, call run_skill directly. Otherwise call update_plan first with the steps.
- run_skill returns ended_by ("jev": the checker judged the criteria met, "timeout": it never did),
  the checker's p_success, and a before and an after image. The checker can be wrong, so look at the images.
- After each skill call update_plan: set each step's status and rewrite world_state from what the images show.
  Keep facts you can no longer see, such as what is inside a closed drawer.
- When you cannot tell from an image whether something is true, call ask_checker for a second opinion.
- If a skill failed, improvise: retry it, add a recovery step, or change the rest of the plan.
- Finish with status success when the goal is done, or needs_human after 3 failed attempts at one step."""

# output_type=Finish makes every turn a tool call, so the run cannot end on stray text.
agent = Agent(
    "anthropic:claude-haiku-5-5",
    deps_type=Episode,
    output_type=Finish,
    instructions=INSTRUCTIONS,
    model_settings={"parallel_tool_calls": False},  # one robot, one action at a time
    defer_model_check=True,
)


def reply(data: dict, frames: list[bytes] = ()) -> ToolReturn:
    """A tool result: JSON for the orchestrator, plus any frames attached as images."""
    return ToolReturn(return_value=data, content=[BinaryContent(f, media_type="image/png") for f in frames] or None)


@agent.tool
def observe(ctx: RunContext[Episode]) -> ToolReturn:
    """Look at the scene right now without moving the robot. Returns robot state and a camera frame."""
    return reply({"state": ctx.deps.world.state()}, [ctx.deps.world.frame()])


@agent.tool
def ask_checker(ctx: RunContext[Episode], statement: str) -> ToolReturn:
    """Ask the checker whether a statement is true in the current camera image, without moving the robot.
    Returns p_true from 0 to 1. Give a statement one image can settle, such as "the drawer is open"."""
    ep = ctx.deps
    frame = ep.world.frame()
    p = jev_p_true(ep, statement, frame)
    if p is None:
        return reply({"error": "no checker is connected; judge from the image"}, [frame])
    record(ep, {"type": "ask", "statement": statement, "p_true": round(p, 2)})
    say(ep, f"ask_checker({statement!r}) p_true={p:.2f}")
    return reply({"p_true": round(p, 2)}, [frame])


@agent.tool
def get_history(ctx: RunContext[Episode], start: float, end: float, fps: float = 1.0) -> ToolReturn:
    """Look at the past: frames and events between two times, in seconds since the episode started."""
    rows = [r for r in ctx.deps.log if start <= r["t"] <= end]
    frames = [r for r in rows if r["frame"]][:: max(1, round(2 / fps))]  # frames are stored at 2 per second
    kept = frames[:MAX_HISTORY_FRAMES]
    data = {
        "frame_times": [r["t"] for r in kept],
        "events": [{"t": r["t"], **r["event"]} for r in rows if r["event"]],
        "truncated": len(frames) > len(kept),
    }
    return reply(data, [r["frame"] for r in kept])


@agent.tool
def update_plan(ctx: RunContext[Episode], steps: list[Step], world_state: str) -> ToolReturn:
    """Write the plan and your current belief about the scene. Send the whole plan every time.
    Steps keep their ids; the harness keeps each step's attempt count and times."""
    ep = ctx.deps
    old = {s["id"]: s for s in ep.ledger["steps"]}
    ep.ledger["steps"] = [{"status": "pending", "attempts": 0, **old.get(s.id, {}), **s.model_dump(exclude_none=True)} for s in steps]
    ep.ledger["world_state"] = world_state
    record(ep, {"type": "plan", "world_state": world_state})
    say(ep, "plan: " + " | ".join(f"{s['id']}. {s['instruction']} ({s['status']})" for s in ep.ledger["steps"]))
    return reply({"ledger": ep.ledger})


@agent.tool
def run_skill(ctx: RunContext[Episode], instruction: str, success_criteria: str, timeout_s: float = 10.0, step_id: int | None = None) -> ToolReturn:
    """Run one skill on the robot and block until the checker says the criteria are met or time runs out.
    instruction goes to the VLA. success_criteria is a statement the checker can judge from an image."""
    return reply(*skill_runner.run_skill(ctx.deps, instruction, success_criteria, timeout_s, step_id))


@agent.tool
def reset(ctx: RunContext[Episode]) -> ToolReturn:
    """Move the arm home and open the gripper with a scripted motion that does not use the VLA.
    Anything in the gripper is put down on the counter."""
    ep, w = ctx.deps, ctx.deps.world
    if w.mug == "gripper":
        w.mug = "counter"
    w.t, w.moving = round(w.t + 2.0, 1), False
    record(ep, {"type": "reset"})
    say(ep, "reset")
    return reply({"state": w.state()}, [w.frame()])
