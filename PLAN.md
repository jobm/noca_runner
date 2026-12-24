# Plan: run NOCA end to end without errors from noca-runner

## Current state
- `noca-run` installs and runs in an instabox sandbox.
- Unit tests pass: 10/10.
- Hosted DeepSeek backend is configured and the router is running.
- `noca-run status` works.
- `noca-run run` fails before a task starts because the sandbox is not linked to a VM.

## Blocker (not from noca-runner code)
- Command: `noca sandbox link docs-native local`
- Error: `secure sandbox credential delivery failed; compatible agent and stdin transport required`
- This is the known NOCA issue #68 (Landlock `/dev/shm` policy on Linux).
- Until NOCA fixes linking, `noca-run run` cannot start a task on this Linux sandbox.

## Next steps
1. Re-test `noca sandbox link docs-native local` after a NOCA update.
2. If linking succeeds, run `noca-run run "Say hello"` and capture the result.
3. If NOCA still fails, test on a supported operator setup (macOS/Apple Silicon or a NOCA-supported Linux environment).
4. After end-to-end success, remove or archive this blocker note.
5. Optional: improve `noca-run run` error output to point to the sandbox link step and NOCA issue #68.