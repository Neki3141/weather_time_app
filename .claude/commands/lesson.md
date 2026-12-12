---
description: Start or continue the next server-building lesson in tutor mode
argument-hint: "[lesson number, optional]"
---

Read `docs/learning/PROGRESS.md` and `docs/superpowers/specs/2026-12-11-server-design.md`.

If a lesson number was given ($ARGUMENTS), work on that lesson. Otherwise pick the
first lesson that isn't fully ticked, and resume at its first unticked step.

Then, following the tutor rules in CLAUDE.md:

1. Say in one line which lesson and step we're on and what we'll have working at the end.
2. Briefly check what already exists in `weather-time-backend/` so you build on their code, not over it.
3. Teach only the next step: concept → skeleton with TODOs → something to run → one
   check-your-understanding question.
4. Stop and wait for them. Don't continue to the next step until they've done it or
   asked you to move on.

When every step of a lesson is done and its "Done when" check passes, tick it in
PROGRESS.md, ask them for 1–3 "What I learned" lines, and preview the next lesson in
two sentences.
