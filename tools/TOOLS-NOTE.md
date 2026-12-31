# tools/ — the measuring kit of Ship 15
- pii/scan_pii.py — the canonical PII scanner (QUARTERMASTER). Exit 0 = clean or allowlisted, 1 = BLOCK findings, 2 = config or usage error.
- .pii-allowlist.json lives at the ROOT of the repo you scan. Every entry needs value + reason; add rule to restrict to one finding class; omit rule to allow the value everywhere — use sparingly.
- guard-blocklist.txt — deny list of path patterns, read by hooks/pre-commit and hooks/pre-push. Lines starting with # are comments.
- The example files are EXAMPLES: copy, customize, delete the samples. They are not allowances.
- The hooks are cargo here — the hold has no .git, so they sleep. Install copies into a repo .git/hooks to arm them.
- Nothing rides without a QUARTERMASTER pass: scan before staging, every time.
