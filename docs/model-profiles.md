# Replaceable inference and vision profiles

Proposed v1 · [P7](https://github.com/DanieleSuppo/piecetogether/issues/39) · [Specification and dependencies](multichannel-spec.md)

Extend existing ModelProvider boundaries for configuration-driven routing, provider-independent context, capability checks and strict validation. Include generic direct and gateway profiles with explicit eligibility controls.

## Configuration boundary

Use the existing ModelProvider abstraction. Associate interpretation, response and vision roles with an approved versioned profile. A profile identifies protocol, allowed endpoint, secret reference, requested model, capabilities, schema constraints, media policy, timeout, pricing version, data-use policy and limits. Capture the effective model when observable. Do not expose credentials in profiles or use vendor conversations as durable memory.

For a supported protocol activate a validated configuration atomically for new turns. Preserve the original profile for retries unless revoked. Suspend revoked work and never forward it silently to another provider. A new protocol may require a separate provider adapter. Keep deterministic development behavior opt-in for fixtures and out of paid failover.

## Spending and failure

Receive external commercial limits without importing application billing. The Core owns token accounting, attempt identity, reservations, actual usage and reconciliation. Reserve worst-case usage atomically before paid work. Unknown tariffs or ambiguous spend block further unbudgeted calls. A timeout does not release a reservation blindly.

- Approved direct profile A changes to eligible gateway profile B between turns. Rebuild context from Core records and validate proposals as usual. Preserve exposed items and evidence.
- Missing vision permission leaves the artifact uninterpreted. Unknown structured output fails validation. A disabled profile sends no data, even on restart.

## Acceptance

Swap supported endpoints between turns without losing history or changing callers. Unsupported vision stays unavailable. No silent paid fallback. A denied profile cannot send requests.
