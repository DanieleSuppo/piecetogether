# Extensible multichannel acquisition and authorized projections

[Specification #37](https://github.com/DanieleSuppo/piecetogether/issues/37) · Design only · 2026-12-29

## Notes

Specify the production boundaries for an authorized participant continuing across verified native channels. Reuse the PRD, existing ChannelPlugin and ModelProvider boundaries, shared persistence and cross-channel Grounding. Keep #12 and #34 closed. #33 is independent.

## Decisions so far

Keep transport capabilities, response eligibility, exposure, Grounding, evidence, scoped knowledge, model execution and recovery in the Core. The consuming application supplies verified identity mappings, policy and domain configuration. Channel choice never grants access to another destination.

## Fog

Provider credentials, deployment-specific verification and live acceptance remain outside documentation work. Scope is limited to the eight linked specifications. Preserve current static development modes and v1 APIs. No implementation or rollout in this change.

## Ticket map

| Ticket | Proposed contract | Depends on |
|---|---|---|
| [P1 · Extensible channel capability contract](https://github.com/DanieleSuppo/piecetogether/issues/38) | [channel-capabilities.md](channel-capabilities.md) | Independent |
| [P2 · Verified runtime identity across native workers](https://github.com/DanieleSuppo/piecetogether/issues/40) | [channel-authority.md](channel-authority.md) | [P1 · Extensible channel capability contract](https://github.com/DanieleSuppo/piecetogether/issues/38) |
| [P3 · Cross-channel context and reactive Grounding](https://github.com/DanieleSuppo/piecetogether/issues/41) | [channel-continuity.md](channel-continuity.md) | [P2 · Verified runtime identity across native workers](https://github.com/DanieleSuppo/piecetogether/issues/40) |
| [P4 · Scoped knowledge, evidence and pending reads](https://github.com/DanieleSuppo/piecetogether/issues/42) | [scoped-knowledge.md](scoped-knowledge.md) | [P3 · Cross-channel context and reactive Grounding](https://github.com/DanieleSuppo/piecetogether/issues/41) |
| [P5 · Scoped export, expiry and erasure](https://github.com/DanieleSuppo/piecetogether/issues/44) | [application-data-lifecycle.md](application-data-lifecycle.md) | [P4 · Scoped knowledge, evidence and pending reads](https://github.com/DanieleSuppo/piecetogether/issues/42) |
| [P6 · Single-node production operating contract](https://github.com/DanieleSuppo/piecetogether/issues/45) | [application-operations.md](application-operations.md) | [P5 · Scoped export, expiry and erasure](https://github.com/DanieleSuppo/piecetogether/issues/44), [P7 · Replaceable inference and vision profiles](https://github.com/DanieleSuppo/piecetogether/issues/39) |
| [P7 · Replaceable inference and vision profiles](https://github.com/DanieleSuppo/piecetogether/issues/39) | [model-profiles.md](model-profiles.md) | Independent |
| [P8 · Reusable connector onboarding specification](https://github.com/DanieleSuppo/piecetogether/issues/43) | [connector-onboarding.md](connector-onboarding.md) | [P1 · Extensible channel capability contract](https://github.com/DanieleSuppo/piecetogether/issues/38), [P2 · Verified runtime identity across native workers](https://github.com/DanieleSuppo/piecetogether/issues/40), [P3 · Cross-channel context and reactive Grounding](https://github.com/DanieleSuppo/piecetogether/issues/41) |

Use the [PRD](PRD.md), [glossary](../GLOSSARY.md), [cross-channel baseline](cross-channel-grounding.md) and [v1 delivery](issue34-delivery.md). These drafts do not describe available production endpoints. A document does not close a delivery ticket.
