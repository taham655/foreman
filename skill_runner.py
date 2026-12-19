from checker import jev_p_success
from config import CHECK_EVERY_S, JEV_YES
from episode import Episode, record, say


def run_skill(ep: Episode, instruction: str, success_criteria: str, timeout_s: float, step_id: int | None) -> tuple[dict, list[bytes]]:
    """Returns the result for the orchestrator and the before and after frames."""
    w = ep.world
    t_start, before = w.t, w.frame()
    ep.vla.start(instruction)
    ended_by, p, next_check = "timeout", 0.0, t_start + CHECK_EVERY_S

    while w.t - t_start < timeout_s:
        ep.vla.step()
        record(ep)
        if w.t >= next_check:
            # ponytail: this check blocks the loop; on a real robot run it in a background thread.
            p = jev_p_success(ep, success_criteria, before, w.frame())
            record(ep, {"type": "check", "p_success": round(p, 2)})
            next_check += CHECK_EVERY_S
            if p >= JEV_YES:
                ended_by = "jev"
                break
    w.moving = False

    for step in ep.ledger["steps"]:
        if step["id"] == step_id:
            step.update(attempts=step["attempts"] + 1, t_start=t_start, t_end=w.t)
    record(ep, {"type": "skill", "instruction": instruction, "ended_by": ended_by, "p_success": round(p, 2)})
    say(ep, f"run_skill({instruction!r}) ended_by={ended_by} p_success={p:.2f}")

    result = {
        "ended_by": ended_by, "p_success": round(p, 2), "t_start": t_start, "t_end": w.t,
        "state": w.state(), "images": ["before the skill", "after the skill"], "ledger": ep.ledger,
    }
    return result, [before, w.frame()]
