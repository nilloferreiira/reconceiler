# Windows Distribution Design (Zero Dependencies)

## Context and goal
Reconciler is a Python CLI used both by humans and by agent CLIs. The immediate need is a Windows distribution that requires zero dependencies on the target machine and can be executed directly by an agent as a shell command. Linux usage remains containerized via Docker.

## Goals
- Provide a single Windows executable (`reconciler.exe`) that runs the existing CLI without requiring Python, uv, or Docker.
- Keep usage identical to the current CLI commands (load/validate/autofix/export/etc.).
- Offer a simple download and run experience suitable for non-technical users.

## Non-goals
- No MSI/Setup installer in this phase.
- No Linux native binary in this phase (Linux stays Docker-first).
- No changes to core business logic or CLI UX.

## Proposed approach
### Windows
- Use PyInstaller to build a one-file executable: `reconciler.exe`.
- Produce release artifacts:
  - `reconciler-win64.zip` containing:
    - `reconciler.exe`
    - `README-WIN.txt` with short instructions (run from current folder or add to PATH).
- Publish via GitHub Releases.

### Linux
- Keep the official flow as Docker-based execution:
  - `docker compose run --rm app reconciler <command>`
- Document this as the recommended approach for Linux (controlled environment).

## CLI usage (agent compatibility)
- Windows: agent runs `reconciler.exe <command>` directly.
- Linux: agent runs `docker compose run --rm app reconciler <command>`.
- Commands remain stable; no new flags or behavioral changes required.

## Build and release pipeline
- Add a GitHub Actions workflow that:
  - Builds `reconciler.exe` on Windows x64.
  - Zips the executable and README.
  - Uploads artifacts to GitHub Releases.
- Versioning ties the executable to the project version.

## Error handling and diagnostics
- Preserve current CLI exit codes and error messages.
- For Windows build issues, fail the workflow with clear logs; no runtime fallback.

## Testing strategy
- Smoke test the Windows exe in CI:
  - Run `reconciler.exe --help` and `reconciler.exe load <fixture>`.
- No new unit tests required in this phase (packaging only).

## Rollout plan
1. Add build workflow and document Windows usage in README.
2. Release a Windows artifact on GitHub.
3. Collect user feedback; consider MSI/Setup if UX friction persists.

## Open questions (resolved)
- Windows distribution uses a portable `.exe` (PyInstaller one-file).
- Linux remains Docker-first.
