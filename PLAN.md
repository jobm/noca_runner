# Plan: run NOCA end to end without errors from noca-runner

## Current state
- `noca-run` installs and runs in an instabox sandbox.
- Unit tests pass: 10/10.
- Hosted DeepSeek backend is configured and the router is running.
- `noca-run status` works.
- `noca-run run` now completes a screenshot task end to end.

## Resolved blocker
- The Linux sandbox link failure was caused by NOCA v0.0.1.
- Upgrade NOCA to v0.0.2 or later, then run `noca sandbox link docs-native local`.
- Verified link succeeds and `noca-run run "Take a screenshot..."` completes with status `succeeded`.

## Notes
- Use NOCA v0.0.2+ on Linux operators.
- Do not use unlinked v0.0.1 sandboxes for task execution.
- If a task loops or does not finish, stop it with `noca task stop` and retry with a clearer instruction.