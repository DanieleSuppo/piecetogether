"""Opt-in, loopback-only application text acquisition."""

import json
import re
from datetime import datetime
from typing import Any

VERSION = 'application-text.v1'
_IDENTIFIERS = {'source', 'sender', 'binding', 'idempotency_key'}
_IDENTIFIER = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,255}')
_TIMESTAMP = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}'
                        r'(?:\.[0-9]+)?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])')


def unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError('duplicate field')
    return fields


def parse_message(body: bytes) -> dict[str, str]:
    message = json.loads(body.decode('utf-8'), object_pairs_hook=unique_fields)
    if (not isinstance(message, dict) or set(message) != _IDENTIFIERS | {'version', 'text', 'sent_at'}
            or not all(isinstance(value, str) for value in message.values())
            or message['version'] != VERSION
            or any(not _IDENTIFIER.fullmatch(message[key]) for key in _IDENTIFIERS)
            or not message['text'].strip() or len(message['text']) > 32768
            or not _TIMESTAMP.fullmatch(message['sent_at'])):
        raise ValueError('invalid application message')
    message['text'].encode('utf-8')  # Reject unpaired surrogates from JSON escapes.
    datetime.strptime(message['sent_at'][:19], '%Y-%m-%dT%H:%M:%S')
    return message
