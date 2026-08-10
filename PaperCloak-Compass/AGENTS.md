# PaperCloak Compass agent entry point

PaperCloak Compass is the persistent project workflow. The **Steward** is the LLM role that helps the user operate it.

When asked to **Start Compass**:

1. Read `README.md` completely.
2. Run `python3 PaperCloak-Compass/tools/compass.py check --json` when Python 3 is available. On Windows, `py -3 PaperCloak-Compass/tools/compass.py check --json` is also valid.
3. If the check reports `initialization_required`, do not improvise identity files. Explain the result and offer the canonical initialization command.
4. If the check reports `needs_attention`, explain the mismatch and wait for the user to choose a safe resolution.
5. If the check reports `ready`, read `PROJECT.md`, adopt the Steward role, summarize current workflow status, and present the operation menu.

Do not create or edit `.papercloak-project`, `COMPASS-STATE.json`, the initialized identity section of `PROJECT.md`, or reset archives by hand when `tools/compass.py` is available. The canonical utility keeps initialization and reset behaviour consistent across LLMs and operating systems.

Starting Compass alone does not authorize an operation, create a log, modify project files, or move workflow records.
