# Contributing Guide

## Workflow (mandatory)
1. **Fork** this repository to your own GitHub account.
2. **Clone your fork** and add the group repo as `upstream`.
3. Create a **feature branch** off `main`:
   `git checkout -b feature/<subteam>-<short-name>`
4. Commit with meaningful messages. Reference the Issue:
   `feat(agent): add intent classifier (#3)`
5. Push to your fork and open a **Pull Request** against `main`.
6. A QA/Code Reviewer must review, comment, and **approve**.
7. **Only the course tutor merges to `main`.** Students must never merge.

## Rules
- No direct commits to `main`.
- No model weights (`.bin`, `.safetensors`, `.pt`, `.gguf`) in Git.
- Every PR must pass CI (`ci.yml`).
- Every task must have a GitHub Issue (minimum 5 issues per group).
- At least one cross-subteam reviewer on each PR.

## Branch naming
`feature/<subteam>-<topic>` e.g. `feature/backend-chat-endpoint`

## Commit style
`type(scope): message` — types: feat, fix, docs, test, chore, refactor.
