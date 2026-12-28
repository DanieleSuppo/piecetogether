"""Core-owned application acquisition identity and authorization snapshot."""

import json
import sqlite3
from dataclasses import asdict, dataclass


# Replay deliberately excludes transport configuration and receipt records.
# An application turn without its grant is unavailable, never legacy evidence.
_GRANT = ("SELECT COALESCE(receipt.grant_snapshot, '') FROM turns owner "
          "LEFT JOIN application_receipts receipt ON receipt.communication_id=owner.id "
          "WHERE owner.channel='application' AND owner.id=")


def grant(db: sqlite3.Connection, communication_id: str) -> str | None:
    row = db.execute(_GRANT + '?', (communication_id,)).fetchone()
    return row[0] if row else None


def in_scope(source_column: str) -> str:
    """SQL predicate for a Core-owned column; bind the current grant separately.

    NULL is the original non-application channel boundary. Apply before LIMIT,
    candidate matching, ranking, or reference validation, in both directions.
    """
    return f'({_GRANT}{source_column}) IS ?'


class ApplicationDenied(PermissionError):
    """The grant is absent, revoked, or no longer authorizes this turn."""


class ApplicationConflict(ValueError):
    """An authorized key already identifies different evidence."""


@dataclass(frozen=True)
class ApplicationScope:
    deployment: str
    actor_id: str
    subject_id: str
    context_ids: tuple[str, ...]
    contract_version: str
    destination: str

    def snapshot(self, source: str, sender: str, binding: str) -> str:
        # Never conflate grants, even if they happen to select the same Actor.
        return json.dumps([source, sender, binding, asdict(self)], sort_keys=True)
