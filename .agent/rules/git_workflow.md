# Project DELTA — Git & Version Control Standing Rules

These rules apply to every session working inside `delta-antigravity-engine`:

1. **Test Gate Before Commit:** Never create a Git commit until `venv/bin/pytest -v` passes 100% of QA checks with zero failures and zero errors.
2. **Conventional Commits & Annotated Releases:** Use Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`) and annotated semantic version tags (`git tag -a vX.Y.Z -m "..."`) for Writing-Freeze / Paper-Lock releases.
3. **Strict Exclusion of `legacy_reference/` and `venv/`:** Never stage, modify, delete, or commit any file under `legacy_reference/` or `venv/`. Always confirm `git status` shows zero files from `legacy_reference/` or `venv/` before committing.
4. **Founder Approval Before Remote Push:** Never run `git push` automatically. Always ask the founder for explicit confirmation before pushing commits or tags to any remote repository.
