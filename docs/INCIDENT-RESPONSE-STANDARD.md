# Incident response standard (IR-1..IR-6)

> **Status: PROPOSED (v0.1.0, 2026-12-27).**
> **Version: v0.1.0.** Grounding: `estate-registries` incidents registry
> (72 records as of 2026-12-22), sys-check hourly gate paging Telegram,
> ADR-0051 capacity exceptions, EP-4/EP-5.

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | all |
| Oracle | `No-oracle: response contract; the incidents registry is the record (EP-5).` |

## Rules

| Id | Rule | Evidence | Why |
|---|---|---|---|
| IR-1 | An observed incident gets a registry record in the session that observes it; "I will file it later" is how lessons die. | REVIEW (EP-5) | the registry only works if it is written in the hot moment |
| IR-2 | Severity is one of exactly three: sev1 fleet-down (workstation unusable, forge down, CI authority down), sev2 one host or service degraded, sev3 cosmetic. | REVIEW (PATTERN R8) | everything-is-P0 vocabularies hide the real fires |
| IR-3 | Response SLA: sev1 in the observing session (all queued work parks), sev2 within 48h, sev3 at the next sweep. | REVIEW | an SLA nobody can quote is a wish |
| IR-4 | Closure requires either a derived rule with evidence (EP-4) or a declared no-action verdict with a reason; closure without either is reopening, not closing. | GATE (registry validation) | the registry already fails on unregistered invariants |
| IR-5 | Capacity and environment exceptions (ADR-0051) are recorded as incidents of class `infra` with owner and review date, so they surface in the same queue as real failures. | REVIEW | wallpaper and exceptions must live in one place to be counted |
| IR-6 | Every sev1/sev2 record names its detection path (sys-check, gate, human) so the fleet's senses can be audited: which detector found what. | REVIEW (EP-4) | detector coverage is measurable only if detections are labelled |

## Adopting

The registry enforces IR-4 today (`validate.py`); IR-1/IR-3 are behavioral
and land through review; IR-6 adds a `detection:` field to the incident
front matter (generator change, one loop).
