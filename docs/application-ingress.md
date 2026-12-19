# Application text ingress v1

**Proposed contract for [#34](https://github.com/DanieleSuppo/piecetogether/issues/34).** No HTTP write endpoint is available at this revision. The [Application State API](application-api.md) still supports only trusted reads. The deployment's existing acquisition worker, identity map, Grounding and retention rules remain authoritative.

## Boundary

A deployment may opt into a separate application channel for a trusted application that authenticates its participants. The proposed transport is a loopback HTTP listener with a dedicated ingestion credential. Reject reader credentials. Never issue an ingestion credential to an end user. A deployment must bind the credential to allowed sources and maintain explicit sender and conversation mappings. Reject unknown or revoked bindings before looking up an existing receipt.

Validate the [request schema](application-ingress.v1.schema.json) before processing. Reject duplicate JSON keys and check calendar validity and timezone at runtime. Identifiers are opaque. The two examples use one technical sender in two independently authorized scopes.

```json
{
  "version": "application-text.v1",
  "source": "inbox-1",
  "sender": "participant-7",
  "binding": "scope-12",
  "idempotency_key": "message-41",
  "sent_at": "2026-12-19T13:15:00Z",
  "text": "I like this shape. I haven't decided on the colour."
}
```

```json
{
  "version": "application-text.v1",
  "source": "inbox-1",
  "sender": "participant-7",
  "binding": "scope-13",
  "idempotency_key": "message-42",
  "sent_at": "2026-12-19T13:15:00Z",
  "text": "I prefer a different shape here."
}
```

1. Resolve the technical sender from the authenticated source and sender mapping. Preserve the Actor across bindings. Resolve the binding separately to an authorized subject, allowed Context boundaries, Domain Contract revision and reply destination. An Actor alone never selects a subject. No caller-supplied trusted fields, authority decisions, Context membership or destinations.
2. Enforce isolation during Context Assembly, reference resolution, interpretation, commit and reply. A thread identifier is insufficient. If an operation cannot be scoped, deny it. Verify authority again before deferred processing or delivery. Never combine messages from different scopes merely because the sender matches.
3. Persist acquisition before acknowledging it. Use a collision-safe identity over deployment, source, sender and idempotency key. Bind the original normalized payload, including binding and timestamp, to that identity. Do not overload the current channel/sender/key tuple or silently discard the binding. Existing internal normalized input cannot accept the proposed envelope directly.
4. Return only an opaque receipt. Process through the existing semantic path. An authorized outbound channel must report actual exposure separately from intake. A receipt, internal proposal, failed delivery or silence never establishes Grounding. An accepted assertion becomes visible through the usual trusted read and event contracts. Readers must enforce their own application permissions.

## Observable outcomes

| Input | Expected behavior |
| --- | --- |
| First authorized request | HTTP 202 after durable acceptance with `{"version":"application-text.v1","receipt_id":"opaque-1","status":"accepted"}`. |
| Identical authorized retry, including after restart | Same receipt. Resume unfinished work safely. No duplicate semantic effects or replies. |
| Same key, changed text, timestamp or binding | HTTP 409. Never replace the original. Check authorization before reporting a conflict. |
| Second example with its distinct key and valid grant | A different receipt. No evidence from the first scope appears in the second. |
| Missing credential or denied mapping | HTTP 401 or 403 respectively. Do not reveal whether another sender, binding or receipt exists. |
| Extra field, unsupported version, blank text or invalid time | HTTP 400. No semantic processing. |
| Evidence expired under retention policy | Respect the Core's expiry and erasure semantics. Do not reconstruct deleted content from retries. |
| Durable store unavailable | HTTP 503 without acknowledgement. Retry with the same key. |

These are proposed acquisition outcomes. They confer no read scope, business authorization or delivery proof. Error responses and logs must omit raw content, credentials and private mappings. Use synthetic data for verification. The first implementation excludes file transfer, dynamic provisioning, live provider calls and changes to the selector.
