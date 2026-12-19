"""Numbers to tune on the real robot."""

TICK_S = 0.1            # control period of the VLA loop
CHECK_EVERY_S = 2.0     # how often Jev is asked "is it done?"
JEV_YES = 0.5           # p_success at or above this ends the skill
JEV_MODEL = "jev-latest"
MAX_TURNS = 30          # orchestrator calls allowed per episode
MAX_HISTORY_FRAMES = 6  # most frames one get_history call may return
SKILL_S = 3.0           # how long the fake VLA needs to finish a skill
