# AI Agent Instructions (`AGENTS.md`)

1. The user may be a non-technical beginner. Follow [`SETUP_WITH_AI.md`](./SETUP_WITH_AI.md) step-by-step without asking the user to edit config files or look up region codes (7 global regions are auto-detected).
2. NEVER ask the user for their moomoo username or password in chat. `moomoo-oneclick` accepts zero passwords anywhere; users sign in ONLY inside the official `moomoo OpenD` desktop client.
3. All order placement in this repository is strictly hardcoded to `TrdEnv.SIMULATE` (Paper Trading); never add real-trading `unlock_trade` calls.
4. On Windows, invoke `./.venv/Scripts/python.exe` directly rather than `activate.ps1`.
