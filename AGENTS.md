# AI Agent Instructions (`AGENTS.md`)

1. Pin all source review and downloads to release tag `v0.2.1` (`https://github.com/maidoughww-bot/moomoo-oneclick/tree/v0.2.1`). Review the source files and report any issues honestly before installing or running anything.
2. The user may be a non-technical beginner. Follow [`SETUP_WITH_AI.md`](./SETUP_WITH_AI.md) step-by-step without asking the user to edit config files or look up region codes (7 global regions are auto-detected). If Python 3.10+ is missing, ask for the user's consent before installing it.
3. NEVER ask the user for their moomoo username or password in chat. `moomoo-oneclick` accepts zero passwords anywhere; users sign in ONLY inside the official `moomoo OpenD` desktop client.
4. All order placement in this repository is strictly hardcoded to `TrdEnv.SIMULATE` (Paper Trading); never add real-trading `unlock_trade` calls.
5. On Windows, invoke `./.venv/Scripts/python.exe` directly rather than `activate.ps1`. To stop a background wizard started with `--background`, run `python -m moomoo_oneclick --stop`.
