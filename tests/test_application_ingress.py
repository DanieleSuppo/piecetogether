"""Application text v1: synthetic contract fixtures and loopback requests only."""

import json
import unittest
from pathlib import Path

from piecetogether.ingress import parse_message


EXAMPLES = [json.loads(block.split('```')[0]) for block in
            (Path(__file__).parents[1] / 'docs/application-ingress.md').read_text().split('```json')[1:]]
FIRST, SECOND = EXAMPLES


class MessageTests(unittest.TestCase):
    def test_examples_and_schema_limits_preserve_opaque_values(self):
        for message in [FIRST, SECOND, dict(FIRST, text='🌍' * 32768, sender='A' * 256,
                                           sent_at='2024-02-29T23:59:59.123456789-04:30')]:
            self.assertEqual(parse_message(json.dumps(message).encode()), message)

    def test_rejects_duplicate_fields_invalid_unicode_and_schema_violations(self):
        encoded = json.dumps(FIRST).encode()
        for raw in [b'[]', b'null', b'\xff', b'{"text":"hidden",' + encoded[1:], b'{}']:
            with self.assertRaises(ValueError):
                parse_message(raw)
        for field, values in {
            'version': ['v2'], 'source': ['-a', 'a\n'], 'sender': [None, 1, 'a' * 257],
            'binding': ['a/b', 'é'], 'idempotency_key': ['', '_key'], 'actor_id': ['admin'],
            'text': [' \t\n', 'x' * 32769, '\ud800'],
            'sent_at': ['2026-02-29T12:00:00Z', '2026-01-01T12:00:00', '2026-01-01 12:00:00Z',
                        '2026-12-19T13:15:00+00:60', '2026-12-19T13:15:00-24:00'],
        }.items():
            for value in values:
                with self.subTest(field=field), self.assertRaises(ValueError):
                    parse_message(json.dumps({**FIRST, field: value}).encode())
