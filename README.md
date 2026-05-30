# Alpha Outcome Scoring Receipt Reducer

A single self-contained Python artifact ([`reducer.py`](reducer.py)) that consumes
sanitized, post-resolution buy-side signal receipts and emits exactly one
deterministic outcome verdict per case.

## Verdicts

`resolved_hit`, `resolved_miss`, `inconclusive`, `stale_unresolved`,
`provenance_gap`, `benchmark_mismatch`, `privacy_block`, `reviewer_escalation`.

## Rule ladder (first match wins)

Gates run before outcome scoring — a blocked, ungrounded, or unbenchmarkable
receipt is never recorded as a hit or miss.

1. `privacy_flag` set → `privacy_block`
2. provenance absent → `provenance_gap`
3. benchmark inconsistent → `benchmark_mismatch`
4. stale / unresolved → `stale_unresolved`
5. resolved, outcome matches claim, confidence supported → `resolved_hit`
6. resolved, definite outcome contradicts claim → `resolved_miss`
7. resolved, weak / mixed / unobserved evidence → `inconclusive`
8. otherwise → `reviewer_escalation` (catch-all; guarantees one verdict per case)

## Run

```sh
python reducer.py
```

Prints stable JSON sorted by `case_id`; each object is `{case_id, verdict, rule_path}`.

## Safety

stdlib only. No network, no external files, no credentials, no arguments. All
inputs are embedded synthetic fixtures — no live market data, proprietary
research, wallet identifiers, dashboards, contributor notes, or real
user-level evidence. CI ([`.github/workflows/run.yml`](.github/workflows/run.yml))
executes the artifact on every push as the reproducibility proof.
