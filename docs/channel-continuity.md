# Cross-channel context and reactive Grounding

Proposed v1 · [P3](https://github.com/DanieleSuppo/piecetogether/issues/41) · [Specification and dependencies](multichannel-spec.md)

Extend the existing cross-channel flow for late fragments, concurrent contexts, partial acceptance, corrections and natural item-specific evidence. Restrict replies to the initiating channel and verified destination.

## Turn and response

Reconcile authorized fragments by Actor, generation and relevant Context, independently of model sessions and transport threads. Preserve sender time, receipt order, message key and quote boundaries. Deduplicate using the transport-specific key. Two transports carrying equivalent text are separate evidence, never automatic confirmation. Serialize semantic effect against current revision. Reconcile concurrent changes before commit.

A reply requires an inbound trigger, valid destination and fresh permission. Reply only on the initiating instance and thread when supported. Apply the earlier of the deployment response deadline and the transport window from original trusted receipt, including on retry. Expiry allows authorized memory processing only. Receive-only channels never trigger alternative outreach. Store outbound ID, source, exposed items and versions before handoff. Distinguish transport acceptance, delivery and reading. Unknown delivery with no safe reconciliation must not trigger blind retries.

## Resolution examples

- A sender supplies an image through A, then identifies a specific feature through B. Resolve the reference only when unique. Answer on B if possible. No outbound to A.
- Two contexts have similar images. Leave unresolved or ask a short question on the current permitted channel.
- Use existing Grounding policy and later item-specific evidence. A quoted acceptance, offline generic yes or repeated earlier message cannot establish acceptance. A correction creates a successor requiring fresh exposure and acceptance. Keep unrelated items intact and preserve prior lineage. A late old message cannot silently restore a superseded value.

## Continuity fixture for acceptance

Exercise the existing correction rules as one sequence, not as independent successful turns. Start with two Grounded Claims in the same Context. Receive a correction to only one claim on another verified channel. Before the successor has its own exposure and later accepted Grounding Item, the original claim remains current and the successor is not trusted. After acceptance, the successor is current, the predecessor retains its correction/supersession lineage and evidence (subject to retention policy), and the unrelated claim is unchanged. Redeliver the earlier Communication and then deliver an older quoted statement: neither silently restores the predecessor nor confirms a pending item. Verify the initiating-channel response rule throughout.

Use a fixed supported profile for the P3 check. In the integrated P7 check, repeat the sequence with an approved profile change between turns, using the same Core-owned history. This does not add P7 as a P3 prerequisite. The [P4 read fixture](scoped-knowledge.md#recovery-fixtures) checks the observable projection of these states; P3 does not require the P4 read API to be implemented first.

## Acceptance

A reference received on one transport can be clarified on another. An ambiguous yes, quoted content, late mail and an unrelated occasion cannot silently ground facts. A receive-only channel never triggers outreach.
