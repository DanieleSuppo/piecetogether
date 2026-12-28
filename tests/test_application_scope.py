import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

from piecetogether.application import ApplicationConflict, ApplicationDenied, ApplicationScope
from piecetogether.contracts import DomainContract
from piecetogether import evaluation, retention
from piecetogether.core import Bootstrap, Core, IdentitySource, connect
from piecetogether.proposals import (
    ClaimOperation, ContextOperation, ContextRequestOperation, DisclosureOperation,
    EntityOperation, GroundingPlanOperation, GroundingResolutionOperation,
    ReferenceResolutionOperation, SemanticProposal,
)


class OldClock(IdentitySource):
    def now(self):
        return '2020-01-01T00:00:00Z'


class Fixture:
    def __init__(self):
        self.operations = ()
        self.packs = []

    def get(self, version):
        return DomainContract(
            version, entity_types={'Subject': {'creation': True, 'attributes': {}}},
            grounding_policies={'p': {'acceptance': ['explicit', 'implicit']}},
            claim_concepts={'note': {'target_types': ['Subject'], 'value': {'type': 'string'},
                                     'grounding_policy': 'p'}},
        )

    def propose(self, inbound, version, pack):
        self.packs.append(pack)
        commit = callable(self.operations)
        return SemanticProposal(1, version, inbound.id, (), 'Understood',
                                self.operations(inbound) if commit else self.operations,
                                intent='semantic_commit' if commit else 'candidate',
                                semantic_revision=pack.semantic_revision if commit else None)


class ApplicationScopeTests(unittest.TestCase):
    def setUp(self):
        self.fixture = Fixture()
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.config = Bootstrap(Path(directory.name) / 'core.sqlite3', {'development:s': 'actor'})
        self.core = Core(self.config, self.fixture, contract_provider=self.fixture)
        self.first = ApplicationScope('local', 'actor', 'one', ('a',), 'development-v1', 'box-one')
        self.second = replace(self.first, subject_id='two', context_ids=('b',), destination='box-two')
        self.grants = {('inbox', 's', 'first'): self.first, ('inbox', 's', 'second'): self.second,
                       ('inbox', 'other', 'first'): replace(self.first, actor_id='other', destination='box-other')}

    def authorize(self, source, sender, binding):
        try:
            return self.grants[source, sender, binding]
        except KeyError:
            raise PermissionError from None

    def message(self, **changes):
        return {'version': 'application-text.v1', 'source': 'inbox', 'sender': 's', 'binding': 'first',
                'idempotency_key': 'key', 'text': 'original', 'sent_at': '2026-12-19T13:15:00Z', **changes}

    def acquire(self, **changes):
        message = self.message(**changes)
        scope = self.authorize(message['source'], message['sender'], message['binding'])
        return self.core.acquire_application(message, scope)

    def test_acquisition_is_durable_unique_and_does_not_process(self):
        with ThreadPoolExecutor(4) as pool:
            receipts = list(pool.map(lambda _: self.acquire(), range(8)))
        restarted = Core(self.config)
        self.assertEqual(set(receipts), {restarted.acquire_application(self.message(), self.first)})
        self.assertEqual(restarted.pending_applications(), [receipts[0]])
        self.assertEqual(restarted.trusted_events(), [])
        for change in ({'binding': 'second'}, {'sent_at': '2026-12-19T13:15:01Z'}, {'text': 'changed'}):
            with self.assertRaises(ApplicationConflict):
                self.acquire(**change)
        with self.assertRaises(ApplicationDenied):
            self.core.acquire_application(self.message(), replace(self.first, destination='remapped'))
        with self.assertRaises(PermissionError):
            self.acquire(sender='other', binding='second')
        other = self.acquire(sender='other')
        self.assertNotEqual(other, receipts[0])

    def test_restart_and_racing_processors_use_one_attempt_and_authorized_destination(self):
        receipt = self.acquire()
        delivered = []
        workers = [Core(self.config) for _ in range(4)]

        def run(worker):
            return worker.process_application(receipt, self.authorize, lambda out: not delivered.append(out))

        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(run, workers))
        self.assertEqual(len(delivered), 1)
        self.assertEqual(delivered[0].recipient, 'box-one')
        self.assertEqual(delivered[0].channel, 'application')
        self.assertNotEqual(results[0]['communication_id'], receipt)
        self.assertEqual(len(self.core.inspect(results[0]['communication_id'])['attempts']), 1)
        self.assertEqual(self.core.pending_applications(), [])

    def test_recheck_before_work_and_delivery_and_resume_same_outbound(self):
        receipt = self.acquire()
        key = ('inbox', 's', 'first')
        self.grants[key] = self.second
        with self.assertRaises(PermissionError):
            self.core.process_application(receipt, self.authorize, self.fail)
        self.grants[key] = self.first
        deliveries = []
        first = self.core.process_application(receipt, self.authorize, lambda out: deliveries.append(out))
        self.assertEqual(first['status'], 'retryable')
        self.assertEqual(self.core.pending_applications(), [receipt])
        recovered = Core(self.config).process_application(receipt, self.authorize, lambda out: not deliveries.append(out))
        self.assertEqual(recovered['status'], 'completed')
        self.assertEqual(deliveries[0], deliveries[1])
        self.assertEqual(self.acquire(), receipt)

    def turn(self, key, text, operations=(), **changes):
        self.fixture.operations = operations
        receipt = self.acquire(idempotency_key=key, text=text, **changes)
        result = self.core.process_application(receipt, self.authorize, self.core.channel.deliver)
        return self.core.inspect(result['communication_id'])

    def expose(self, key='one', **changes):
        turn = self.turn(key, 'private-' + key, (
            EntityOperation('subject', 'Subject'), ClaimOperation('note', 'subject', 'note', 'blue', 'p'),
            GroundingPlanOperation('p', ('note',), 'implicit', ('subject',)),
        ), **changes)
        self.assertEqual(turn['status'], 'completed')
        return {item['candidate_id']: item['id'] for item in turn['grounding_items']}

    def test_no_cross_scope_history_in_either_direction_or_for_other_sender(self):
        first = self.expose()
        for options in ({'binding': 'second'}, {'sender': 'other'}):
            turn = self.turn('probe', 'blue', **options)
            self.assertEqual(turn['status'], 'completed')
            self.assertNotIn('private-one', str(turn))
            self.assertNotIn(first['note'], str(turn))
        self.fixture.operations = ()
        result = self.core.accept(dict(channel='development', sender='s', idempotency_key='legacy',
                                       text='legacy-secret', sent_at=self.message()['sent_at']))
        self.assertNotIn('private-one', str(self.core.inspect(result['communication_id'])))
        same = self.turn('repeat', 'blue')
        self.assertNotIn('legacy-secret', str(same))
        self.assertIn(first['note'], str(same))
        self.assertEqual(same['inbound']['actor_id'], 'actor')

    def test_foreign_pending_and_unauthorized_context_do_not_commit_or_reply(self):
        first = self.expose()
        for options in ({'binding': 'second'}, {'sender': 'other'}):
            turn = self.turn('forged', 'subject yes', lambda inbound: (
                GroundingResolutionOperation(first['subject'], 'p', inbound.id, 'explicit', 'accepted',
                                             evidence_span='subject yes'),), **options)
            self.assertEqual(turn['status'], 'rejected')
            self.assertIsNone(turn['outbound'])
        self.assertEqual(self.core.trusted_events(), [])
        self.assertEqual(self.turn('unauthorized', 'new', (ContextOperation('rogue'),))['status'], 'rejected')

    def test_correction_needs_new_exposure_then_acceptance_and_publishes_once(self):
        first = self.expose()
        self.expose('two', binding='second')  # Same Actor and identical terms must not cause ambiguity.
        def correct(inbound):
            return (GroundingResolutionOperation(first['subject'], 'p', inbound.id, 'implicit', 'accepted',
                                                 rationale='subject sì', evidence_span='subject sì'),
                    GroundingResolutionOperation(first['note'], 'p', inbound.id, 'implicit', 'corrected',
                                                 evidence_span='blue no green', successor_ids=('new',)),
                    ClaimOperation('new', 'subject', 'note', 'green', 'p'),
                    GroundingPlanOperation('p', ('new',), 'implicit'))
        corrected = self.turn('correct', 'subject sì; blue no green', correct)
        self.assertEqual(corrected['status'], 'completed')
        self.assertIn('green', corrected['outbound']['text'])
        successor = corrected['grounding_items'][0]
        self.assertEqual(successor['outcome'], 'pending')
        self.assertFalse(self.core.current_view()['assertion_sets'])
        accepted = self.turn('accept', 'green yes', lambda inbound: (
            GroundingResolutionOperation(successor['id'], 'p', inbound.id, 'explicit', 'accepted',
                                         evidence_span='green yes'),))
        self.assertEqual(accepted['status'], 'completed')
        view = self.core.current_view()
        self.assertEqual(view['assertion_sets'][0]['heads'][0]['value'], 'green')
        events = self.core.trusted_events()
        self.assertTrue(events)
        self.turn('accept', 'green yes')
        self.assertEqual(self.core.trusted_events(), events)
        entity = view['entities'][0]['id']
        for operation in (EntityOperation(entity, 'Subject', action='resolve'),
                          ReferenceResolutionOperation('entity', 'known', entity),
                          DisclosureOperation(entity, 'continuity'),
                          ContextRequestOperation((entity,), 'continuity', 1)):
            foreign = self.turn(operation.kind, entity, (operation,), binding='second')
            self.assertEqual(foreign['status'], 'rejected')
            self.assertIsNone(foreign['outbound'])
            self.assertNotIn('green', str(foreign['trace']['context_pack']))

    def test_crash_after_mailbox_write_does_not_replace_a_checkpoint_after_context_changes(self):
        receipt = self.acquire()
        self.fixture.operations = (EntityOperation('subject', 'Subject'),
                                   GroundingPlanOperation('p', (), 'implicit', ('subject',)))
        def crash(outbound):
            self.core.channel.deliver(outbound)
            raise InterruptedError('mailbox acknowledgement lost')
        first = self.core.process_application(receipt, self.authorize, crash)
        self.assertEqual(first['status'], 'retryable')
        self.assertEqual(self.core.inspect(first['communication_id'])['grounding_items'], [])
        self.turn('later', 'another communication')
        worker = Core(self.config, self.fixture, contract_provider=self.fixture)
        resumed = worker.process_application(receipt, self.authorize, worker.channel.deliver)
        self.assertEqual(resumed['status'], 'completed')
        self.assertEqual(len(worker.inspect(first['communication_id'])['grounding_items']), 1)
        self.assertEqual(len(self.fixture.packs), 2)
        with connect(self.config.database) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM deliveries').fetchone()[0], 2)

    def test_revocation_after_interpretation_fences_delivery_and_exposure(self):
        receipt = self.acquire()
        self.fixture.operations = (EntityOperation('subject', 'Subject'),
                                   GroundingPlanOperation('p', (), 'implicit', ('subject',)))
        def authorize(*key):
            if self.fixture.packs:
                raise ApplicationDenied
            return self.authorize(*key)
        result = self.core.process_application(receipt, authorize, self.fail)
        self.assertEqual(result['status'], 'retryable')
        self.assertFalse(self.core.inspect(result['communication_id'])['grounding_items'])
        self.assertEqual(self.core.trusted_events(), [])

    def test_worker_crash_does_not_leave_a_permanent_processing_obligation(self):
        class Interrupted:
            def propose(self, *args):
                raise SystemExit
        self.core = Core(self.config, Interrupted(), identity_source=OldClock())
        receipt = self.acquire()
        with self.assertRaises(SystemExit):
            self.core.process_application(receipt, self.authorize, self.fail)
        worker = Core(self.config, identity_source=OldClock())
        self.assertEqual(worker.pending_applications(), [receipt])
        worker.process_application(receipt, self.authorize, worker.channel.deliver)
        self.assertEqual(worker.expire_records()['communications_erased'], 1)

    def test_expiry_erases_mailbox_and_snapshot_without_reconstructing_retry(self):
        self.core = Core(self.config, identity_source=OldClock())
        receipt = self.acquire()
        self.core.process_application(receipt, self.authorize, self.core.channel.deliver)
        self.assertEqual(self.core.expire_records()['communications_erased'], 1)
        with connect(self.config.database) as db:
            dump = '\n'.join(db.iterdump())
            self.assertNotIn('original', dump)
            self.assertNotIn('box-one', dump)
        self.core = Core(self.config)
        with self.assertRaises(retention.RetentionUnavailable):
            self.acquire()
        with self.assertRaises(retention.RetentionUnavailable):
            self.core.process_application(receipt, self.authorize, self.fail)
        self.assertEqual(self.core.pending_applications(), [])

    def test_retention_and_erasure_purge_receipts(self):
        for terminal in (True, False):
            config = replace(self.config, database=self.config.database.with_name(f'{terminal}.sqlite3'))
            self.core = Core(config)
            receipt = self.acquire()
            if terminal:
                Core(replace(config, retention=retention.RetentionPolicy(communications='delete'))).apply_retention()
            else:
                self.assertTrue(self.core.erase_all()['local_logical_complete'])
            with connect(config.database) as db:
                self.assertNotIn(receipt, '\n'.join(db.iterdump()))
            with self.assertRaises(retention.RetentionUnavailable):
                self.acquire()

    def test_legacy_replay_snapshot_without_grants_never_treats_application_as_legacy(self):
        self.expose()
        self.fixture.operations = ()
        message = dict(channel='development', sender='s', idempotency_key='legacy',
                       text='blue', sent_at=self.message()['sent_at'])
        case = evaluation.capture(self.core, lambda recorder: recorder.accept(message))
        self.assertNotIn('private-one', str(case.steps[0]['selection']))
        self.assertTrue(evaluation.replay(case).matched)

    def test_identity_is_not_delimiter_concatenation(self):
        acquire = self.core.acquire_application
        receipts = {acquire(self.message(source='a:b', sender='c'), self.first),
                    acquire(self.message(source='a', sender='b:c'), self.first),
                    acquire(self.message(source='a', sender='b:c'), replace(self.first, deployment='other'))}
        self.assertEqual(len(receipts), 3)
