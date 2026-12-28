"""Opt-in, loopback-only application text acquisition."""

import hmac
import json
import os
import re
import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

from .application import ApplicationConflict, ApplicationDenied, ApplicationScope
from .retention import RetentionBusy, RetentionUnavailable
from .application_api import ApplicationApiConfig

if TYPE_CHECKING:
    from .core import Core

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


@dataclass(frozen=True)
class IngressConfig:
    host: str
    port: int
    secret_reference: str
    grants: Mapping[tuple[str, str, str], ApplicationScope]

    def __post_init__(self) -> None:
        if (self.host != '127.0.0.1' or type(self.port) is not int or not 0 <= self.port <= 65535
                or not self.grants):
            raise ValueError('invalid application ingress configuration')
        object.__setattr__(self, 'grants', MappingProxyType(dict(self.grants)))

    @classmethod
    def from_dict(cls, data: Any) -> 'IngressConfig':
        required = {'port', 'secret_reference', 'deployment', 'contract_version', 'grants'}
        if (not isinstance(data, dict) or set(data) - {'host'} != required
                or not isinstance(data['grants'], list)
                or not all(isinstance(data[k], str) and data[k].strip()
                           for k in ('deployment', 'secret_reference', 'contract_version'))):
            raise ValueError('invalid application ingress configuration')
        grants = {}
        actors: dict[tuple[str, str], str] = {}
        boundaries: dict[tuple[str, str], tuple[str, tuple[str, ...]]] = {}
        fields = {'source', 'sender', 'binding', 'actor_id', 'subject_id', 'destination', 'context_ids'}
        for item in data['grants']:
            if (not isinstance(item, dict) or set(item) != fields
                    or not isinstance(item['context_ids'], list) or not item['context_ids']
                    or not all(isinstance(item[k], str) and _IDENTIFIER.fullmatch(item[k])
                               for k in fields - {'context_ids'})
                    or not all(isinstance(v, str) and _IDENTIFIER.fullmatch(v) for v in item['context_ids'])):
                raise ValueError('invalid application grant')
            source, sender, binding = item['source'], item['sender'], item['binding']
            key = source, sender, binding
            contexts = tuple(sorted(item['context_ids']))
            boundary = item['subject_id'], contexts
            if (key in grants or len(set(contexts)) != len(contexts)
                    or actors.setdefault((source, sender), item['actor_id']) != item['actor_id']
                    or boundaries.setdefault((source, binding), boundary) != boundary):
                raise ValueError('ambiguous application grant')
            grants[key] = ApplicationScope(data['deployment'], item['actor_id'], item['subject_id'],
                                           contexts, data['contract_version'], item['destination'])
        return cls(data.get('host', '127.0.0.1'), data['port'], data['secret_reference'], grants)

    def authorize(self, source: str, sender: str, binding: str) -> ApplicationScope:
        try:
            return self.grants[source, sender, binding]
        except KeyError:
            raise ApplicationDenied from None

    def credential(self, references: dict[str, str], api: ApplicationApiConfig | None) -> str:
        token = os.environ.get(references.get(self.secret_reference, ''), '')
        if (not token or len(token) > 1024 or not token.isascii() or not token.isprintable()
                or ' ' in token or (api and token in api.resolve_credentials(references))):
            raise ValueError('application ingress requires a dedicated credential')
        return token


_UNAVAILABLE = (OSError, sqlite3.Error, RetentionBusy, RetentionUnavailable)
_MAX_BODY = 512 * 1024  # Includes JSON escape expansion for 32,768 non-BMP characters.


class IngressServer(ThreadingHTTPServer):
    # Wait for accepted work when shutting down normally. Crash recovery uses turns.
    daemon_threads = False

    def __init__(self, core: 'Core'):
        from .core import DevelopmentChannel
        config = core.config.application_ingress
        if config is None:
            raise ValueError('application ingress is disabled')
        self.core = core
        self.config = config
        self._token = config.credential(core.config.secret_references, core.config.application_api)
        self.mailbox = DevelopmentChannel(core.config.database)
        super().__init__((config.host, config.port), _Handler)
        try:
            for receipt in core.pending_applications():
                self.resume(receipt)
        except _UNAVAILABLE:
            # Keep the listener available to return 503 while storage recovers.
            pass

    def resume(self, receipt: str) -> None:
        try:
            self.core.process_application(receipt, self.config.authorize, self.mailbox.deliver)
        except _UNAVAILABLE:
            # Includes PermissionError on revoked or changed grants. Never bypass it.
            return

    def handle_error(self, request: Any, client_address: Any) -> None:
        # socketserver's default traceback can contain private request data.
        return


class _Handler(BaseHTTPRequestHandler):
    server: IngressServer
    timeout = 10

    def log_message(self, format: str, *args: object) -> None:
        return

    def send_error(self, code: int, message: str | None = None, explain: str | None = None) -> None:
        # Never reflect malformed request lines, methods, or headers.
        self.respond(code, error='invalid_request')

    def respond(self, code: int, **body: str) -> None:
        encoded = json.dumps(body, separators=(',', ':')).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(encoded)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(encoded)

    def do_POST(self) -> None:
        headers = self.headers.get_all('Authorization', [])
        if (len(headers) != 1 or not headers[0].isascii()
                or not hmac.compare_digest(headers[0], 'Bearer ' + self.server._token)):
            return self.respond(401, error='unauthorized')
        if self.path != '/v1/messages':
            return self.respond(404, error='not_found')
        lengths = self.headers.get_all('Content-Length', [])
        if (len(lengths) != 1 or not re.fullmatch('[0-9]{1,6}', lengths[0])
                or not 0 < int(lengths[0]) <= _MAX_BODY or 'Transfer-Encoding' in self.headers
                or self.headers.get_content_type() != 'application/json'):
            return self.respond(400, error='invalid_request')
        try:
            length = int(lengths[0])
            body = self.rfile.read(length)
            if len(body) != length:
                raise ValueError('incomplete request')
            message = parse_message(body)
            grant = self.server.config.authorize(message['source'], message['sender'], message['binding'])
            receipt = self.server.core.acquire_application(message, grant)
        except ApplicationDenied:
            return self.respond(403, error='forbidden')
        except ApplicationConflict:
            return self.respond(409, error='conflict')
        except (ValueError, RecursionError):
            return self.respond(400, error='invalid_request')
        except _UNAVAILABLE:
            return self.respond(503, error='unavailable')
        try:
            self.respond(202, version=VERSION, receipt_id=receipt, status='accepted')
        finally:
            self.server.resume(receipt)
