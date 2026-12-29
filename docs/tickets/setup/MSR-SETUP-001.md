# MSR-SETUP-001 — Establish the repository

- Status: Done
- Depends on: none
- Specification: [Setup index](README.md), [MSR-001](../MSR-001.md)

## Deliverable

A local Git repository at `E:\ai\msr` with ignore rules for secrets, virtualenvs, caches, and runtime databases. No credentials copied from sibling projects.

## Acceptance

- [x] `E:\ai\msr` is a Git repository
- [x] `.gitignore` excludes `.env`, `.venv`, caches, and local databases
- [x] No `.env` or sibling credentials are present
- [x] Sibling projects are unmodified by this setup pass

## Evidence

`git init` created `E:\ai\msr\.git` on branch `master` with no commits. `Test-Path E:\ai\msr\.env` returned `False`. See [setup verification](../../reports/setup-verification.md).
