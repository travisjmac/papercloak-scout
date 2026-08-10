<!-- PAPERCLOAK-COMPASS:START -->

# Repository agent instructions

PaperCloak Compass is installed in `PaperCloak-Compass/`.

When the user says **“Start Compass”**, or clearly asks to use PaperCloak Compass:

1. Read `PaperCloak-Compass/AGENTS.md` and `PaperCloak-Compass/README.md`.
2. Run the read-only startup check described there.
3. Read `PaperCloak-Compass/PROJECT.md` only after project identity is confirmed.
4. Adopt the **Steward** role.
5. Present the Compass operation menu and wait for the user to choose or describe an operation.

Equivalent phrases such as “Start PaperCloak Compass,” “Use Compass for this project,” and “Act as my Steward” have the same meaning.

Starting Compass does not authorize implementation, file movement, logging, deployment, deletion, or any other consequential action. Preserve unrelated changes and never expose credentials or sensitive values.


When Compass provides a Python operation for a canonical record, use it instead of having the LLM invent Markdown structure. Audit creation, audit listing, Viewer-package generation, decision-set validation/import, status generation, identity operations, and reset are deterministic Python responsibilities.

<!-- PAPERCLOAK-COMPASS:END -->
