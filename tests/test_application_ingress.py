"""Application text v1: synthetic contract fixtures and loopback requests only."""

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, redirect_stderr
from dataclasses import replace
from http.client import HTTPConnection
from io import StringIO
import unittest
from unittest.mock import patch
from pathlib import Path

from test_application_scope import Fixture
from piecetogether.application_api import ApplicationApiServer
from piecetogether.proposals import (
    ClaimOperation, EntityOperation, GroundingPlanOperation, GroundingResolutionOperation,
)
from piecetogether.core import Bootstrap, Core, DevelopmentChannel
from piecetogether.ingress import parse_message


EXAMPLES = [json.loads(block.split('```')[0]) for block in
            (Path(__file__).parents[1] / 'docs/application-ingress.md').read_text().split('```json')[1:]]
FIRST, SECOND = EXAMPLES


def deployment():
    grants = [dict(source='inbox-1', sender=sender, binding=f'scope-{n}', actor_id=actor,
                   subject_id=f'subject-{n}', context_ids=[f'boundary-{n}'], destination=f'{sender}-{n}')
              for sender, actor, scopes in [('participant-7', 'alice', [12, 13]), ('participant-8', 'bob', [12])]
              for n in scopes]
    return {
        'database': 'core.sqlite3', 'identities': {},
        'secret_references': {'ingest': 'PT_TEST_WRITE', 'read': 'PT_TEST_READ'},
        'application_api': {'host': '127.0.0.1', 'port': 0, 'credentials': [
            {'secret_reference': 'read', 'scopes': ['state:read', 'events:consume']}]},
        'application_ingress': {'deployment': 'local', 'secret_reference': 'ingest', 'port': 0,
                                'contract_version': 'development-v1', 'grants': grants},
    }


class LocalDeployment(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'config.json'
        env = patch.dict(os.environ, PT_TEST_WRITE='write-opaque', PT_TEST_READ='read-opaque')
        env.start()
        self.addCleanup(env.stop)

    def load(self, data=None):
        self.path.write_text(json.dumps(data or deployment()))
        return Bootstrap.from_file(self.path)


class DeploymentTests(LocalDeployment):
    def test_cli_requires_explicit_ingress_and_never_falls_back_to_jsonl(self):
        data = deployment()
        del data['application_ingress']
        data['identities'] = {'development:s': 'alice'}
        self.load(data)
        result = subprocess.run([sys.executable, '-m', 'piecetogether', '--config', str(self.path),
                                 '--serve-ingress'], input='private', capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertEqual(result.stderr, 'Invalid or unavailable application ingress configuration/state.\n')

    def test_programmatic_config_cannot_rebind_or_mutate_a_running_grant(self):
        config = self.load().application_ingress
        with self.assertRaises(ValueError):
            replace(config, host='0.0.0.0')
        with self.assertRaises(TypeError):
            config.grants['inbox-1', 'participant-7', 'scope-12'] = None

    def test_explicit_grants_preserve_actor_not_scope(self):
        config = self.load().application_ingress
        self.assertEqual(config.host, '127.0.0.1')
        a, b = [config.authorize('inbox-1', 'participant-7', m['binding']) for m in EXAMPLES]
        self.assertEqual(a.actor_id, b.actor_id)
        self.assertNotEqual(a.subject_id, b.subject_id)
        self.assertNotEqual(a.context_ids, b.context_ids)
        self.assertNotEqual(a.destination, b.destination)
        self.assertEqual(config.authorize('inbox-1', 'participant-8', 'scope-12').actor_id, 'bob')
        with self.assertRaises(PermissionError):
            config.authorize('inbox-1', 'participant-8', 'scope-13')

    def test_rejects_ambiguous_mappings_wrong_contract_remote_or_shared_credential(self):
        grants = deployment()['application_ingress']['grants']
        for change in [dict(host='0.0.0.0'), dict(port=True), dict(secret_reference='read'),
                       dict(contract_version='stale'), dict(grants=[]), dict(grants=grants * 2),
                       dict(grants=[dict(grants[0], context_ids=[])]),
                       dict(grants=[grants[0], dict(grants[1], actor_id='bob')]),
                       dict(grants=[grants[0], dict(grants[2], subject_id='different')])]:
            data = deployment()
            data['application_ingress'].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.load(data)
        with patch.dict(os.environ, PT_TEST_WRITE='read-opaque'), self.assertRaises(ValueError):
            self.load()


class TransportTests(LocalDeployment):
    @contextmanager
    def serve(self, core):
        from piecetogether.ingress import IngressServer
        with IngressServer(core) as server:
            self.port = server.server_port
            thread = threading.Thread(target=server.serve_forever, args=(0.01,))
            thread.start()
            try:
                yield
            finally:
                server.shutdown()
                thread.join()

    def post(self, message=FIRST, token='write-opaque', path='/v1/messages'):
        connection = HTTPConnection('127.0.0.1', self.port, timeout=5)
        try:
            body = message if isinstance(message, bytes) else json.dumps(message).encode()
            headers = {'Content-Type': 'application/json'}
            if token:
                headers['Authorization'] = f'Bearer {token}'
            connection.request('POST', path, body, headers)
            response = connection.getresponse()
            return response.status, json.loads(response.read())
        finally:
            connection.close()

    def test_separate_credentials_pre_core_rejections_and_sanitized_errors(self):
        core = Core(self.load())
        api = ApplicationApiServer(core)
        api.start()
        self.addCleanup(api.close)
        for path in ['/v1/state?actor_id=alice', '/v1/events']:
            reader = HTTPConnection(api.base_url.split('//')[1], timeout=3)
            reader.request('GET', path, headers={'Authorization': 'Bearer write-opaque'})
            self.assertEqual(reader.getresponse().status, 401)
            reader.close()
        logs = StringIO()
        with redirect_stderr(logs), self.serve(core), patch.object(core, 'acquire_application') as acquire:
            for token in [None, 'read-opaque', 'wrong']:
                self.assertEqual(self.post(token=token), (401, {'error': 'unauthorized'}))
            for change in [dict(sender='unknown'), dict(source='unknown'), dict(binding='unknown'),
                           dict(sender='participant-8', binding='scope-13')]:
                self.assertEqual(self.post(dict(FIRST, **change)), (403, {'error': 'forbidden'}))
            for message in [dict(FIRST, trusted=True), dict(FIRST, text=' '), b'{"text":"private",',
                            b'{"sender":"x",' + json.dumps(FIRST).encode()[1:]]:
                self.assertEqual(self.post(message), (400, {'error': 'invalid_request'}))
            self.assertEqual(self.post(path='/v1/state')[0], 404)
            acquire.assert_not_called()
            for failure in (sqlite3.OperationalError, PermissionError):
                acquire.side_effect = failure('private write-opaque')
                self.assertEqual(self.post(), (503, {'error': 'unavailable'}))
        self.assertEqual(logs.getvalue(), '')

    def test_receipt_write_failure_rolls_back_turn_before_retry(self):
        core = Core(self.load())
        with sqlite3.connect(core.config.database) as db, self.serve(core):
            db.execute("CREATE TRIGGER blocked BEFORE INSERT ON application_receipts "
                       "BEGIN SELECT RAISE(ABORT, 'private'); END")
            self.assertEqual(self.post(), (503, {'error': 'unavailable'}))
            self.assertEqual(core.pending_applications(), [])
            db.execute('DROP TRIGGER blocked')
            self.assertEqual(self.post()[0], 202)
        self.assertEqual(core.pending_applications(), [])

    def test_concurrent_retries_conflicts_restart_and_revocation(self):
        core = Core(self.load())
        with patch.object(core.model, 'propose', wraps=core.model.propose) as propose, self.serve(core):
            with ThreadPoolExecutor(4) as pool:
                responses = list(pool.map(lambda _: self.post(), range(8)))
            status, body = responses[0]
            self.assertEqual(status, 202)
            self.assertEqual(body, {'version': FIRST['version'], 'receipt_id': body['receipt_id'], 'status': 'accepted'})
            self.assertTrue(all(result == responses[0] for result in responses))
            for change in [dict(text='changed'), dict(sent_at='2026-12-19T13:15:00.0Z'), dict(binding='scope-13')]:
                self.assertEqual(self.post(dict(FIRST, **change))[0], 409)
        self.assertEqual(propose.call_count, 1)
        self.assertEqual(core.pending_applications(), [])
        with self.serve(Core(self.load())):
            self.assertEqual(self.post(), responses[0])
            self.assertNotEqual(self.post(SECOND)[1]['receipt_id'], body['receipt_id'])
        data = deployment()
        data['application_ingress']['grants'].pop(0)
        with self.serve(Core(self.load(data))):
            self.assertEqual(self.post()[0], 403)
            self.assertEqual(self.post(dict(FIRST, text='changed'))[0], 403)

    def test_exposed_then_accepted_message_reaches_authenticated_state_and_events_once(self):
        fixture = Fixture()
        core = Core(self.load(), fixture, contract_provider=fixture)
        fixture.operations = (EntityOperation('subject', 'Subject'),
                              ClaimOperation('note', 'subject', 'note', 'blue', 'p'),
                              GroundingPlanOperation('p', ('note',), 'implicit', ('subject',)))
        with patch.object(fixture, 'propose', wraps=fixture.propose) as propose, self.serve(core):
            self.assertEqual(self.post(dict(FIRST, text='blue'))[0], 202)
        exposed = core.inspect(propose.call_args.args[0].id)
        self.assertEqual(exposed['outbound']['recipient'], 'participant-7-12')
        items = {item['candidate_id']: item['id'] for item in exposed['grounding_items']}
        self.assertFalse(core.trusted_events())
        fixture.operations = lambda inbound: (
            GroundingResolutionOperation(items['subject'], 'p', inbound.id, 'implicit', 'accepted',
                                         rationale='subject sì', evidence_span='subject sì'),
            GroundingResolutionOperation(items['note'], 'p', inbound.id, 'explicit', 'accepted',
                                         evidence_span='blue yes'))
        acceptance = dict(FIRST, text='subject sì; blue yes', idempotency_key='accept')
        with self.serve(core):
            receipt = self.post(acceptance)
            self.assertEqual(receipt[0], 202)
            self.assertEqual(self.post(acceptance), receipt)
        api = ApplicationApiServer(core)
        api.start()
        self.addCleanup(api.close)

        def get(path):
            connection = HTTPConnection(api.base_url.split('//')[1], timeout=3)
            try:
                connection.request('GET', path, headers={'Authorization': 'Bearer read-opaque'})
                response = connection.getresponse()
                self.assertEqual(response.status, 200)
                return json.loads(response.read())
            finally:
                connection.close()

        state = get('/v1/state?actor_id=alice')
        self.assertEqual(state['assertion_sets'][0]['heads'][0]['value'], 'blue')
        self.assertEqual(len(get('/v1/events')['events']), 1)
        self.assertNotIn(receipt[1]['receipt_id'], str(state))

    def test_ack_precedes_delivery_and_restart_resumes_authorized_work(self):
        core = Core(self.load())
        release = threading.Event()
        with patch.object(DevelopmentChannel, 'deliver', side_effect=lambda out: release.wait(5) and False), self.serve(core):
            try:
                status, body = self.post()
                self.assertEqual(status, 202)
                self.assertEqual(core.pending_applications(), [body['receipt_id']])
                self.assertEqual(core.trusted_events(), [])
            finally:
                release.set()
        self.assertEqual(core.pending_applications(), [body['receipt_id']])
        data = deployment()
        data['application_ingress']['grants'].pop(0)
        with self.serve(Core(self.load(data))):
            self.assertEqual(self.post()[0], 403)
        self.assertEqual(core.pending_applications(), [body['receipt_id']])
        with self.serve(Core(self.load())):
            pass
        self.assertEqual(core.pending_applications(), [])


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
