# Verified runtime identity across native workers

Proposed v1 · [P2](https://github.com/DanieleSuppo/piecetogether/issues/40) · [Specification and dependencies](multichannel-spec.md)

Resolve verified technical identities through an external authority into one stable actor and relationship generation across workers. Keep static development mappings compatible. Harden email sender verification and private messaging identity.

## Resolution boundary

The plugin verifies the transport evidence and submits the channel type, instance, verified sender handle, message ID, original arrival position, operation and binding epoch to a trusted resolver. Response is either denial or one opaque Actor, partition generation, applicable destination constraint, policy revision, decision reference and expiry. Distinguish Actor from Entity and Context. Scope includes deployment and generation. Never join senders on text or display name.

Only verified, aligned sender evidence from the configured receiving boundary is acceptable for live mail. From alone is insufficient. A private bot uses its transport-verified numeric sender. A linking proof is a single-use control exchange, never model input. Keep static development examples and the separate v1 application grant partition unchanged.

## State and recovery

Set an activation watermark for every binding epoch. Reject older or indeterminate backlog, including after unlink, reassignment, restart or reactivation. Recheck before acquisition, paid processing, commit and outbound handoff. On transient resolver failure keep the transport recoverable without accepting unauthorized evidence. On definitive denial retain only safe rejection metadata. Apply a revocation fence before processing delayed work.

- Valid: inbox-a and bot-b independently resolve to actor-7, generation-3. Either worker can continue a pending item in that generation.
- Denied: a pre-link message reaches bot-b after generation-4 is activated. It belongs to neither the new history nor a new model call. Unlinking bot-b leaves inbox-a intact.

## Acceptance

Untrusted From, replayed pairing proof and ambiguous subjects are denied before inference. Unlinking one transport keeps others operational. Deferred work rechecks authority.
