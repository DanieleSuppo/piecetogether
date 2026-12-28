# Single-node production operating contract

Proposed v1 · [P6](https://github.com/DanieleSuppo/piecetogether/issues/45) · [Specification and dependencies](multichannel-spec.md)

Define packaging requirements for local listeners and workers, consistent configuration, durable storage, locks, health, backups, restore, secret rotation, maintenance and provider failure. Preserve deterministic development behavior.

## Deployment responsibilities

One active volume owner per deployment. Run native workers, private readers and maintenance with consistent database and artifact paths, scope-aware versions, Domain Contract and resolver settings. Preserve local listener isolation, distinct service credentials, local advisory locks and the existing deterministic development mode. Never expose maintenance through a channel.

Readiness depends on configuration, supported versions, storage ownership, policy and resolver availability. Liveness reports process health separately. Disable a failed connector independently. Record age of outstanding work, uncertain sends, model failures, expense, space, backup age and maintenance obligations without content or routing identifiers. Rotate credentials under controlled restart.

## Recovery sequence

1. Fence workers, outbound processing and paid calls. Assert sole ownership. Restore database including journal-consistent data and artifacts to one coherent point.
2. Apply an independent current revocation and erasure register before normal recovery. Without it remain closed.
3. Reconcile epochs, transport checkpoints, outstanding expense reservations, semantic commits and uncertain handoffs. Resume only safe work under fresh permission.
4. Reject a rollback that loses scope or erasure protections. A second owner is denied. A valid restore preserves unrelated evidence without emitting duplicate replies.

## Acceptance

One writer deployment owns the volume. A second owner is refused. Recovery restores a coherent database and ArtifactStore before work resumes. No paid fallback or data emission during recovery.
