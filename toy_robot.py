import io
from dataclasses import dataclass

from PIL import Image, ImageDraw

from config import SKILL_S, TICK_S


@dataclass
class World:
    """The robot, the scene and the camera."""

    t: float = 0.0
    drawer: str = "closed"  # closed | open
    mug: str = "counter"    # counter | gripper | drawer
    mug_upright: bool = True
    moving: bool = False

    def state(self) -> dict:
        """What the robot's own sensors report. Where the mug and drawer are is only in the image."""
        return {"t": self.t, "gripper_holding": self.mug == "gripper", "arm_moving": self.moving}

    def frame(self) -> bytes:
        """The camera image as PNG bytes: a side view of the counter, drawer, mug and gripper."""
        img = Image.new("RGB", (448, 320), "white")
        d = ImageDraw.Draw(img)
        d.line([(20, 200), (428, 200)], fill="saddlebrown", width=6)             # counter top
        d.rectangle([300, 206, 420, 290], outline="gray", width=3)               # cabinet
        d.text((340, 270), "cabinet", fill="gray")
        if self.drawer == "open":                                                # tray pulled out to the left
            d.rectangle([306, 214, 414, 258], fill="dimgray")                    # the empty slot it left
            d.line([(200, 214), (200, 258), (300, 258), (300, 214)], fill="black", width=4)
            d.text((205, 264), "drawer (open)", fill="black")
        else:
            d.rectangle([306, 214, 414, 258], fill="burlywood", outline="black", width=3)
            d.text((325, 230), "drawer (closed)", fill="black")
        if self.mug != "drawer" or self.drawer == "open":                        # a closed drawer hides the mug
            x, y = {"counter": (110, 197), "gripper": (224, 130), "drawer": (250, 255)}[self.mug]
            w, h = (26, 40) if self.mug_upright else (40, 26)
            d.rectangle([x - w // 2, y - h, x + w // 2, y], fill="royalblue")
            d.text((x - 10, y - h - 14), "mug", fill="royalblue")
        jaw = 132 if self.mug == "gripper" else 80
        d.line([(202, jaw), (202, jaw - 50), (246, jaw - 50), (246, jaw)], fill="black", width=4)
        d.line([(224, jaw - 50), (224, 0)], fill="black", width=4)
        out = io.BytesIO()
        img.save(out, format="PNG")
        return out.getvalue()


@dataclass
class FakeVLA:
    """Like a real VLA it takes an instruction, moves a little each tick, and never says when it is done."""

    world: World
    instruction: str = ""
    elapsed: float = 0.0
    grasps: int = 0
    succeeded: bool = False  # the true outcome; only read when no Jev key is set

    def start(self, instruction: str) -> None:
        self.instruction, self.elapsed, self.succeeded = instruction.lower(), 0.0, False

    def step(self) -> None:
        """One control tick. Real version: action = vla(camera, instruction); robot.apply(action)."""
        self.world.t = round(self.world.t + TICK_S, 1)
        self.elapsed = round(self.elapsed + TICK_S, 1)
        self.world.moving = self.elapsed < SKILL_S
        if self.elapsed == SKILL_S:
            self._apply_effect()

    def _apply_effect(self) -> None:
        w, said = self.world, self.instruction
        if "pick" in said and "mug" in said and w.mug == "counter":
            self.grasps += 1
            if self.grasps == 1:
                w.mug_upright = False  # scripted failure: the first grasp knocks the mug over
                return
            w.mug = "gripper"
        elif ("place" in said or "put" in said) and "mug" in said and w.mug == "gripper" and w.drawer == "open":
            w.mug, w.mug_upright = "drawer", True
        elif "open" in said and "drawer" in said and "mug" not in said:
            w.drawer = "open"
        elif "close" in said and "drawer" in said and "mug" not in said:
            w.drawer = "closed"
        else:
            return  # unknown instruction or unmet precondition: the arm moves and nothing changes
        self.succeeded = True
