from dataclasses import dataclass, field

from typesafe_sdk import TypeSafeClient

from toy_robot import FakeVLA, World


@dataclass
class Episode:
    """Everything one run needs. Every tool receives it as ctx.deps."""

    goal: str
    jev: TypeSafeClient | None = None
    world: World = field(default_factory=World)
    log: list = field(default_factory=list)
    # ponytail: the episode store lives in memory; write rows and frames to disk on a real robot.

    def __post_init__(self) -> None:
        self.vla = FakeVLA(self.world)
        self.ledger = {"goal": self.goal, "steps": [], "world_state": ""}


def record(ep: Episode, event: dict | None = None) -> None:
    """Append one row to the episode store. A camera frame is kept twice a second."""
    keep_frame = event is None and round(ep.world.t * 10) % 5 == 0
    ep.log.append({
        "t": ep.world.t, "state": ep.world.state(), "instruction": ep.vla.instruction,
        "frame": ep.world.frame() if keep_frame else None, "event": event,
    })


def say(ep: Episode, text: str) -> None:
    """Print one line of the run's trace, stamped with episode time."""
    print(f"[{ep.world.t:5.1f}s] {text}")
