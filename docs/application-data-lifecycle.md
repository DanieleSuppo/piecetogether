# Scoped export, expiry and erasure

Proposed v1 · [P5](https://github.com/DanieleSuppo/piecetogether/issues/44) · [Specification and dependencies](multichannel-spec.md)

Specify privileged export and erasure for a subject partition and its exact grants, distinct from existing whole-store retirement. Cover traces, protected evidence, outbound copies, artifacts, indexes, events, replay and external obligations.

## Privileged operation boundary

A verified maintenance request carries request ID, operation, authorized generation set, cutoff, policy revision and expiry. Ordinary readers, messages and model outputs cannot invoke it. Separate authorized export, ordinary expiry, binding removal and erasure. Export an allowed snapshot without freezing active conversations. Never substitute whole-store retirement for scoped erasure.

Enumerate exact grants, artifacts, dependent claims, pending items, events, communications, outbox, diagnostics and external obligations. Preflight shared storage and maintenance coordination. Fence the scope durably before erasure. Preserve unrelated references and bytes still needed elsewhere. Sweep staged and derived copies. Do not recover old payloads from retries. Preserve minimal non-content suppression markers only under policy. An unresolved dependency keeps the operation incomplete.

## Status and examples

Return request identity, phase, aggregate counts and outstanding obligations. A repeated request for the same operation resumes or returns the same final disposition. Changed target under the same ID conflicts. Interrupted removal of scope A resumes behind its fence while B remains usable. A restored checkpoint cannot re-import erased A. An external copy still pending cannot be reported as removed. Keep existing global maintenance safeguards intact.

## Acceptance

Interrupted removal resumes with scope fenced. Unrelated scopes and shared bytes still needed elsewhere survive. Old receipts cannot recreate evidence. Pending external erasure is not reported as complete.
