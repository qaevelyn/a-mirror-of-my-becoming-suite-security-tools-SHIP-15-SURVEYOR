<img width="1560" height="460" alt="ship15-surveyor-lockup-2026-12-28" src="https://github.com/user-attachments/assets/c868ef9d-5253-4085-aee6-a86202e92196" />

# A Mirror of My Becoming™ Ship 15 — The Surveyor™

**The fleet security toolkit — every hull inspected before it sails.**

## What this ship is

The Surveyor™ is the fleet's inspection. It is the security tooling built with AI after the AWS cloud security curriculum, and it is what every hull is checked against before it sails: nothing personal rides, secrets are caught at the gate, and the inspection receipts sail with the cargo — `SHA256SUMS` and a manifest in every bundle.

This README is the manual for the cargo. It names each tool, what it does, and how to run it. It says what is **in** the bundle and what is **referenced, not redistributed** — the receipts and the audit record live in the owner's provenance repo, as evidence, and are not cargo here.

## The tools this repo carries

| Tool | What it does | How to run it |
|---|---|---|
| `tools/pii/scan_pii.py` | The canonical PII/secret gate — the Quartermaster. Deterministic: no ML, no confidence scores, no guessing. Every BLOCK finding cites a rule id, the exact file:line, and a fixed human-written explanation. | `python3 tools/pii/scan_pii.py --staged` (pre-commit) · `--git-diff SPEC` · `PATH...` · `--all` · `--private` · `--allowlist FILE` |
| `tools/tm_guard.py` | The trademark/brand-integrity scanner — the mark check before anything goes out. | run before commit; it prints file:line for bare marks, per the Registry of Marks |
| `tools/hooks/pre-commit` + `tools/hooks/pre-push` + `tools/guard-blocklist.txt` | The preventive controls — a path blocklist gate; secrets and retired paths are caught before they leave. | `git config core.hooksPath tools/hooks` in the repo that carries them; the blocklist template is the ruled list |
| `tools/mirror_guard.py` + `lexicon.json` + `doi_ledger.json` | The content-integrity gate — lexicon sweep, first-use ™, DOI ledger. | run against the corpus; the two data files travel with the tool |
| `tools/py_preflight.py` | Environment hardening for the scanners — named failures, no silent tracebacks, no wedge. | run before the scanners in a session |
| `tools/history/privacy_rewrite_p2.sh` | The surgical privacy rewrite, one pass — executed once in October 2026 under owner GO. **Cargo as a runbook, not a scheduled run.** Read it fully before any re-run. | read the header; do not run without the owner's word |

Owner: Evelyn Caro (qaevelyn) — https://qaevelyn.github.io
License: AGPL-3.0-or-later (`LICENSE`) for the tools · CC BY-NC-ND 4.0 for this README's prose · commercial licensing: `LICENSE-COMMERCIAL.md`
Status: the tools this repo carries. Files are idempotent: existing in place, appended, never renamed.

<img width="1344" height="768" alt="ship15-surveyor-lockup" src="https://github.com/user-attachments/assets/0ae650eb-2450-48bc-a1cf-72234cfd5a01" />

## The instruction set (Ida B. Wells standard)

1. **Verify before publish.** Every claim links its receipt. A claim without a receipt is a draft, not a record.
2. **Fail closed.** A guard that catches a problem is the system working. Named STOPs, no silent passes.
3. **No guessing.** Unknown is probed; a failed probe stops. A clean abort with a receipt beats a confident wrong output.
4. **Idempotent names.** No versions, no date suffixes on files of record. Existing in place, appended, never renamed.
5. **Append-only records.** Worklogs, receipts, board rows — appended, dated, never edited after the fact.
6. **No PII into public artifacts.** The scanner is the gate; the allowlist is ruled with a reason, not silently bypassed.
7. **Receipts, paste-backable.** Evidence lines the owner can paste back without summarizing.
8. **The floor never moves.** Not for speed, not for a deadline, not because a collaborator suggested it would be easier.

## What is referenced, not redistributed

The inspection receipts — the drift receipt for the scanner family, the gate-installation runs, the red-team record of the November–December verification pass, the audit reports — are **evidence, not cargo**. They live in the owner's provenance repo and are referenced here by name; they are not redistributed here. The spread's "What the inspection covers" tells that story; this README says where the story's receipts live.

## Integrity

`SHA256SUMS` is regenerated over the final ruled file set only — never hand-edited, never covering ruled-out files. `MANIFEST.md` lists the ruled-in cargo with its origin. This repo is pushed once the listed set is final and this README is aligned to the house instruction style used by the other ship repos.
