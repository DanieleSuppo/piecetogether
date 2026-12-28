# #34 — Authenticated application text acquisition

- Ticket: [#34](https://github.com/DanieleSuppo/piecetogether/issues/34).
- Authority: [#35](https://github.com/DanieleSuppo/piecetogether/pull/35), [v1 contract and examples](application-ingress.md), [request schema](application-ingress.v1.schema.json), [Application State API](application-api.md), [PRD](PRD.md) §§10, 16, 17 and [glossary](../GLOSSARY.md). The proposal describes the pre-implementation revision; its wire fixtures are unchanged.
- Fixed review base: `12335a97d78b55964f03744c9f60b33011d8b713` (`origin/main` at branch creation).
- Implementation branch: `implement/34-application-text-ingress`.
- Verification seams: actual loopback HTTP listeners, temporary SQLite deployments, Core acquisition and recovery, deterministic model fixtures, local mailbox, Grounding Items, Current Trusted View and immutable events. No live credentials, paid inference, real erasure or external delivery.

## Run locally

Use one static deployment file, for example `deployment.json` below. Supply distinct opaque bearer values through the named environment variables. Do not put secret values in JSON, logs, source control or end-user clients. The submitting application must verify participants **before** choosing a technical sender. This listener authenticates the application, not its end users.

```json
{
  "database": "var/core.sqlite3",
  "identities": {},
  "contract_version": "development-v1",
  "secret_references": {"writer": "PT_INGRESS_TOKEN", "reader": "PT_READER_TOKEN"},
  "application_api": {
    "host": "127.0.0.1", "port": 8080,
    "credentials": [{"secret_reference": "reader", "scopes": ["state:read", "events:consume"]}]
  },
  "application_ingress": {
    "deployment": "example-local", "port": 8081,
    "secret_reference": "writer", "contract_version": "development-v1",
    "grants": [
      {"source": "inbox-1", "sender": "participant-7", "binding": "scope-12", "actor_id": "alice", "subject_id": "subject-12", "context_ids": ["boundary-12"], "destination": "box-7-12"},
      {"source": "inbox-1", "sender": "participant-7", "binding": "scope-13", "actor_id": "alice", "subject_id": "subject-13", "context_ids": ["boundary-13"], "destination": "box-7-13"},
      {"source": "inbox-1", "sender": "participant-8", "binding": "scope-12", "actor_id": "bob", "subject_id": "subject-12", "context_ids": ["boundary-12"], "destination": "box-8-12"}
    ]
  }
}
```

```sh
python3 -m piecetogether --config deployment.json --serve-ingress
# Optional, in another process with the same configuration:
python3 -m piecetogether --config deployment.json --serve-api
```

`application_ingress` and `--serve-ingress` are both required. The listener binds IPv4 loopback only. The optional reader uses a separate port, token and process. `identities` is the existing channel identity map; an empty map here enables no development senders. Use deterministic local adapters. Email and Telegram continue to use their existing channel configurations. Keep all processes sharing a database on the scope-aware code version.

Send either exact [fixture](application-ingress.md) to `POST http://127.0.0.1:8081/v1/messages` with `Authorization: Bearer <writer-token>`, `Content-Type: application/json` and a single `Content-Length`. UTF-8 only; 512 KiB body limit including escapes, no chunked transfer. Send exactly seven fields. Identifiers use the schema's ASCII alphabet and 256-character bound. Text must be nonblank and at most 32,768 characters. Use a valid calendar timestamp with `T` and `Z` or a numeric offset. Duplicate JSON keys, extra authority fields, unpaired surrogates and unsupported versions are invalid.

## Authorization, failure and replay

- The writer's allowed sources are exactly those with configured grants. A `(source, sender)` maps to one Actor. A `(source, binding)` maps to one subject and nonempty set of Context boundaries. An exact triple grants access to one destination. No implicit links or registration. Stop the old listener, change configuration and restart to revoke or rotate. Never reuse a deployment identifier for a different deployment.
- Subject and Context identifiers are opaque partition labels, not lookups into arbitrary existing trusted Entities or Contexts. The complete grant, including sender, binding, Actor, deployment, destination and Contract revision, partitions evidence. No implicit sharing even between grants to the same Actor. Context mutation and media are denied. Readers remain responsible for their own application permissions.
- `401` missing/invalid writer credential; `403` unavailable grant or changed authority; `400` invalid request; `409` authorized key reused with different text, binding or timestamp. Do not retry these unchanged without resolving the cause. Errors never echo the request. The read listener accepts no application writes.
- `202` returns only `version`, `receipt_id` and `status: accepted`. One SQLite transaction inserts the Communication and opaque receipt. The deduplication identity is a JSON tuple of deployment, source, sender and key. JSON field order is irrelevant; timestamp spelling and text are preserved. No semantic result or delivery guarantee is implied.
- On storage failure (`503`) or a lost response, retry the same envelope and key after recovery. An authorized identical retry returns the original receipt. The worker also revisits unfinished turns at startup. It checks the stored grant against current mappings before work and handoff. A local file lock serializes application processing across workers; SQLite transactions do not span model calls or mailbox handoff. Use a local filesystem supporting advisory locks. Keep the `.application.lock` sibling in place during operation.
- The deterministic mailbox records the authorized recipient under a stable outbound ID. A lost handoff acknowledgement reuses the saved reply. Only an accepted handoff permits exposure; only later sender evidence can resolve it. A correction requires a newly exposed successor and subsequent acceptance. The default development model echoes text, not domain understanding. Tests inject deterministic typed proposals to exercise actual Grounding and trusted reads. No sender polling endpoint or real delivery provider is provided.
- [Retention and erasure](core-retention.md) take precedence over replay. Ordinary expiry removes eligible payloads, mailbox copies and grant snapshots while retaining deduplication metadata. A retry cannot reconstruct expired evidence; unavailable processing returns `503` without a receipt. Never clear a retirement or erasure fence. Application receipt retry is not evaluation replay: legacy evaluation snapshots without grants cannot use application evidence as unscoped history.

## Red/green cycles and regression coverage

Each cycle used `python3 -m unittest discover -s tests -p <file> -v` on the named file.

1. `test_application_ingress.py`: missing `piecetogether.ingress` → 2 parser tests passed against both approved examples and invalid envelopes. Bootstrap rejected `application_ingress` → 4 tests passed with static source/sender/binding grants and separate credential checks.
2. The same file initially had 3 errors importing `IngressServer` → 7 tests passed with loopback acquisition, concurrent retries, restart, revocation and delayed delivery. CLI exit 2 instead of 1 and a storage permission error reported as 403 instead of 503 → 8 passed after explicit CLI integration and separate authorization errors.
3. The HTTP flow also verifies one accepted assertion through authenticated `/v1/state` and `/v1/events`. A failing SQLite trigger proves receipt insertion failure cannot acknowledge a turn. Programmatic host replacement initially failed to raise `ValueError` → 11 passed with loopback enforcement and immutable grants.
4. `test_application_scope.py`: after a mailbox write and lost acknowledgement, a later Context change caused `reprocess_required` instead of `completed`. Recovery now retries the validated outbound checkpoint instead of replacing it. The suite also covers worker interruption, authority changes after interpretation, racing processors, legacy replay isolation, expiry and both terminal fences. All 13 tests passed.
5. An intermediate full run (561 tests, 247.495 s) exposed that recovery failure and the erasure inventory assertion `34 != 33`. `test_erasure.py` now includes the receipt table in the real populate-and-purge exercise. All 35 tests passed.

The scope tests exercise a shared Actor across two bindings and a second sender with only one grant. They check Context Assembly in both directions against legacy channels, reject foreign pending items and trusted Entity references, and require fresh exposure and later acceptance of a correction before `green` becomes trusted. Replaying acceptance leaves the event list unchanged. The HTTP tests use the same deterministic proposal fixture and read back a grounded value and one event with the separate reader credential.

## Verification before independent review

- Baseline `python3 -m unittest discover -s tests -v`: 542 tests passed (175.433 s).
- `python3 -m unittest discover -s tests -p test_application_ingress.py -v`: 11 passed (3.149 s).
- `python3 -m unittest discover -s tests -p test_application_scope.py -v`: 13 passed (5.238 s).
- `python3 -m unittest discover -s tests -p test_erasure.py -v`: 35 passed (13.479 s).
- CLI smoke: launched `--serve-ingress` twice on temporary storage with the configuration above, synthetic environment values, a free loopback port and the first contract fixture. Both responses were 202 with identical receipts. Both processes exited cleanly on SIGINT with empty stdout and stderr.
- Final `python3 -m unittest discover -s tests -v`: 566 tests passed (194.109 s), including the existing CLI, Email, Telegram, State API, retention and evaluation suites.
- `uvx mypy --strict piecetogether`: `Success: no issues found in 22 source files`.
- `git diff --check` and branch diff whitespace check: exit 0.

## Operational boundaries

Disable intake by stopping the listener. Keep scope-aware readers, workers and maintenance tools in place after accepting application data: the new table is additive, but old binaries do not know its visibility or erasure rules. Do not drop the receipt table or restore erased data for rollback. This is a local deterministic increment, not a production rollout, a provisioning service, an attachment endpoint or a change to selection policy. Independent review and merge belong to the coordinator.
