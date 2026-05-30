#!/usr/bin/env python3
"""Alpha Outcome Scoring Receipt Reducer.

Consumes sanitized, post-resolution buy-side signal receipts and emits exactly
one deterministic outcome verdict per case via a first-match-wins rule ladder.

Self-contained: stdlib only, no network, no external files, no credentials, no
arguments. All inputs are embedded synthetic fixtures. Privacy-safe by design --
no wallet identifiers, proprietary research, live market data, dashboards, real
user-level evidence, or contributor notes are present or required.

Run:  python reducer.py
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass

# --- Verdict vocabulary (the only values the reducer may emit) -----------------
RESOLVED_HIT = "resolved_hit"
RESOLVED_MISS = "resolved_miss"
INCONCLUSIVE = "inconclusive"
STALE_UNRESOLVED = "stale_unresolved"
PROVENANCE_GAP = "provenance_gap"
BENCHMARK_MISMATCH = "benchmark_mismatch"
PRIVACY_BLOCK = "privacy_block"
REVIEWER_ESCALATION = "reviewer_escalation"


@dataclass(frozen=True)
class Receipt:
    """Minimal sanitized input schema for a post-resolution signal receipt."""

    case_id: str
    signal_type: str            # e.g. "momentum", "mean_reversion", "event"
    claimed_direction: str      # "long" | "short" | "neutral"
    resolution_status: str      # "resolved" | "unresolved" | "stale"
    observed_outcome: str       # "up" | "down" | "flat" | "unknown"
    benchmark_state: str        # "consistent" | "inconsistent" | "unavailable"
    provenance_present: bool    # is the evidence chain attached?
    confidence_supported: bool  # was the claimed confidence corroborated?
    privacy_flag: bool          # does the receipt trip a privacy boundary?


def score(r: Receipt) -> tuple[str, str]:
    """Map one receipt to (verdict, rule_path). First match wins.

    Gates (privacy -> provenance -> benchmark) deliberately precede outcome
    scoring: a receipt that is blocked, ungrounded, or unbenchmarkable must
    never be recorded as a hit or miss.
    """
    # 1. Privacy gate -- never score a receipt that trips a privacy boundary.
    if r.privacy_flag:
        return PRIVACY_BLOCK, "rule_1_privacy_flag"

    # 2. Provenance gate -- no evidence chain means the outcome is unscorable.
    if not r.provenance_present:
        return PROVENANCE_GAP, "rule_2_provenance_absent"

    # 3. Benchmark gate -- an inconsistent benchmark invalidates comparison.
    if r.benchmark_state == "inconsistent":
        return BENCHMARK_MISMATCH, "rule_3_benchmark_inconsistent"

    # 4. Liveness gate -- stale or unresolved signals cannot be scored yet.
    if r.resolution_status in ("stale", "unresolved"):
        return STALE_UNRESOLVED, "rule_4_stale_or_unresolved"

    # --- At this point the receipt is resolved, grounded, and benchmarked. ---

    # Direction the claim implies vs the direction the market actually moved.
    direction_to_outcome = {"long": "up", "short": "down", "neutral": "flat"}
    expected = direction_to_outcome.get(r.claimed_direction)

    # 5. Clean hit -- outcome matches the claim and confidence was corroborated.
    if (
        r.observed_outcome != "unknown"
        and expected is not None
        and r.observed_outcome == expected
        and r.confidence_supported
    ):
        return RESOLVED_HIT, "rule_5_outcome_matches_supported"

    # 6. Clean miss -- a definite outcome that contradicts the claim.
    if (
        r.observed_outcome not in ("unknown", "flat")
        and expected is not None
        and r.observed_outcome != expected
    ):
        return RESOLVED_MISS, "rule_6_outcome_contradicts"

    # 7. Inconclusive -- resolved but evidence is weak, mixed, or unobserved.
    if r.observed_outcome == "unknown" or not r.confidence_supported:
        return INCONCLUSIVE, "rule_7_weak_or_mixed_evidence"

    # 8. Catch-all -- anything still ambiguous goes to a human reviewer.
    return REVIEWER_ESCALATION, "rule_8_ambiguous_catch_all"


# --- Embedded synthetic fixtures: exactly one per verdict ----------------------
FIXTURES: list[Receipt] = [
    # clean hit: long claim, market up, confidence corroborated
    Receipt("case_001_clean_hit", "momentum", "long", "resolved", "up",
            "consistent", True, True, False),
    # clean miss: long claim, market down
    Receipt("case_002_clean_miss", "momentum", "long", "resolved", "down",
            "consistent", True, True, False),
    # inconclusive: resolved but outcome unobserved
    Receipt("case_003_inconclusive", "event", "short", "resolved", "unknown",
            "consistent", True, False, False),
    # stale unresolved: never resolved within horizon
    Receipt("case_004_stale", "mean_reversion", "short", "unresolved",
            "unknown", "consistent", True, False, False),
    # provenance gap: evidence chain missing
    Receipt("case_005_provenance_gap", "momentum", "long", "resolved", "up",
            "consistent", False, True, False),
    # benchmark mismatch: benchmark inconsistent
    Receipt("case_006_benchmark", "event", "long", "resolved", "up",
            "inconsistent", True, True, False),
    # privacy block: trips a privacy boundary
    Receipt("case_007_privacy", "momentum", "long", "resolved", "up",
            "consistent", True, True, True),
    # reviewer escalation: long claim but the market went flat. Not a hit
    # (flat != up), not a miss (the miss rule excludes "flat"), and not
    # inconclusive (outcome is known and confidence IS supported) -> catch-all.
    Receipt("case_008_escalation", "event", "long", "resolved", "flat",
            "consistent", True, True, False),
]


def reduce_all(receipts: list[Receipt]) -> list[dict]:
    """Score every receipt and return verdicts sorted by case_id."""
    out = []
    for r in receipts:
        verdict, rule_path = score(r)
        out.append({
            "case_id": r.case_id,
            "verdict": verdict,
            "rule_path": rule_path,
        })
    return sorted(out, key=lambda o: o["case_id"])


def main() -> None:
    verdicts = reduce_all(FIXTURES)
    print(json.dumps(verdicts, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
