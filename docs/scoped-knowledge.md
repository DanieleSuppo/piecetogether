# Scoped knowledge, evidence and pending reads

Proposed v1 · [P4](https://github.com/DanieleSuppo/piecetogether/issues/42) · [Specification and dependencies](multichannel-spec.md)

Provide authorized per-partition snapshots, scoped changes, exposed pending items, source metadata, attribution and optional redacted evidence previews. Preserve trusted v1 semantics.

## Consumer read specification

A service-authenticated request includes a current partition authorization, generation, permitted fields and optional cursor. Actor-only filtering is insufficient. Resolve a consistent snapshot with a trusted revision, separate pending revision and watermark. Re-authorize referenced targets and each page. Reject the entire affected projection on mixed references. Preserve the existing trusted-only State API contract. Keep internal working candidates and evaluation traces private.

A trusted item carries stable item ID, concept, value, context reference, status, source reference, source channel and date, applicable acceptance reference and optional acceptance channel without access to the original message, conflicts, supersession links and availability. A separate collection is limited to already exposed unresolved items allowed by policy. No new inferred content in either view. Support minimal redacted excerpts or previews only under specific permission and while evidence is available. Recheck authorization on fetch.

## Recovery fixtures

- One item has source channel A and acceptance channel B. Both references survive without exposing routing identities. Expired evidence returns unavailable metadata only.
- An expired pending item changes only the pending revision. Refresh without requiring a trusted event.
- A repeated event ID has one effect. Two different events in the same commit both count. Bind cursors to scope, generation, filters and revisions. On invalidation discard the page and restart from a scoped snapshot. A cross-partition cursor is denied.

For the correction sequence in [P3](channel-continuity.md#continuity-fixture-for-acceptance), compare authorized snapshots before correction, after exposure while the successor is pending, and after its accepted Grounding. While pending, the original Grounded Claim remains current; only the already exposed successor may appear in the authorized pending collection. After acceptance, the successor is current and the predecessor is historical, not a second current value. The unrelated claim remains unchanged. Preserve source and acceptance references independently, the correction/supersession relationship and applicable availability metadata. Verify that an older or replayed Communication does not restore the retired value. These assertions concern the existing Current Trusted View and its permitted history/projections; they do not authorize a new historical-content endpoint or bypass retention, revocation or redaction.

## Acceptance

A source and confirmation may have different transports. Mixed targets fail closed. No internal proposal, raw mailbox, full transcript or secret leaks. Expired previews cannot be fetched.
