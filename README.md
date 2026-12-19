# Foreman

Orchestrator breaks a goal into short skills for a VLA. Jev judges each skill from camera frames, and Haiku replans when one fails. The robot and the VLA are toy stand-ins, so it runs on a laptop.

## Run

```bash
cp .env.example .env
uv run --env-file .env main.py "put the mug in the drawer"
```

Fill in both keys in `.env` before running. Each run prints a trace and saves a replay to `episode.gif`.

## Files

| File | What it does |
|---|---|
| `main.py` | Starts one episode and saves the replay |
| `orchestrator.py` | Defines the Haiku agent, its instructions and its tools |
| `skill_runner.py` | Runs one skill until Jev says yes or time runs out |
| `checker.py` | Asks Jev a yes/no question about camera frames |
| `episode.py` | Holds the plan, the world state and the log of every tick |
| `toy_robot.py` | Fakes the robot, camera and VLA. Replace this file to use a real robot |
| `config.py` | Holds the numbers to tune, such as the check interval and Jev's threshold |
| `viewer.py` | Turns the logged frames into `episode.gif` |

## .env

| Variable | What it is |
|---|---|
| `ANTHROPIC_API_KEY` | Claude API key for the Haiku orchestrator |
| `JEV_API_KEY` | TypeSafe API key for the Jev checker |
