# Reusable connector onboarding specification

Proposed v1 · [P8](https://github.com/DanieleSuppo/piecetogether/issues/43) · [Specification and dependencies](multichannel-spec.md)

Document a reusable connector worksheet for transport verification, manifest, media, ordering, private replies, webhook or polling, retry, monitoring and retirement. Include a synthetic third transport and optional WhatsApp Cloud API illustration.

## Connector worksheet

Use one worksheet per new trusted connector. Supply channel type, instance scope, supported manifest version, supported linking method, trusted evidence, activation watermark, normalized message identifiers, ordering, delivery proof, permitted response destination, media limits, redaction and decommissioning behavior. Declare which features are absent. Identify polling or callback ownership and how credentials rotate. A transport replacement within one channel should reuse its semantic mapping.

## Worked example

A synthetic feed accepts verified private text and images via signed callbacks. Its cursor is a monotonically increasing sequence per instance and sender. It cannot deliver replies. Accept a callback only after verification, scope resolution and replay checks. Save durably before acknowledging. A duplicate with the same key and payload has one effect. A changed payload requires explicit edit handling or rejection. Deactivation freezes the cursor and invalidates queued delivery. A new activation starts at a verified watermark.

An optional WhatsApp Cloud API worksheet would record verified business endpoint and sender, callback verification, message and media identifiers, applicable reply window and status callbacks. No assumption of provisioning, provider approval or mandatory rollout.

## Compatibility

A connector using known capabilities needs no semantic storage migration. A genuinely new capability requires versioned review before enablement. Record examples for late delivery, invalid proof, expired media, restart, unknown capability and retirement without losing shared knowledge.

## Acceptance

An additional transport with known capabilities needs no semantic storage migration. A receive-only variant works. Replayed callbacks do not duplicate effects. Disabled connectors cannot deliver queued messages.
