"""Stage 8 write tests against temporary copies; never mutate the runtime DB."""
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from fastapi import HTTPException, Response
from pydantic import ValidationError
from backend import request_service as service, records
from backend.database import DATABASE, connection, transaction
from backend.main import app

class RequestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/'test.sqlite3'
        with connection(DATABASE, readonly=True) as source, closing(sqlite3.connect(self.path)) as dest:
            source.backup(dest)
            dest.execute('PRAGMA journal_mode=WAL')
        for module in (service, records):
            p = patch.object(module, 'DATABASE', self.path)
            p.start(); self.addCleanup(p.stop)
        with connection(self.path, readonly=True) as c:
            self.community = c.execute('SELECT community_id FROM communities ORDER BY community_id LIMIT 1').fetchone()[0]
        self.payload = dict(community_id=self.community, service_type='general_health', requested_capacity=3, priority='routine')

    def create(self):
        return service.create_request(service.RequestCreate(**self.payload), Response())

    def count(self, table):
        with connection(self.path, readonly=True) as c:
            return c.execute('SELECT count(*) FROM '+table).fetchone()[0]

    def reject(self, code, fn):
        with self.assertRaises(HTTPException) as exc:
            fn()
        self.assertEqual(exc.exception.status_code, code)

    def test_create_edit_retrieve_cancel(self):
        self.assertIn('post', app.openapi()['paths']['/api/requests'])
        self.assertIn('patch', app.openapi()['paths']['/api/requests/{request_id}'])
        n, a = self.count('service_requests'), self.count('audit_logs')
        r = self.create()
        self.assertEqual(r.status, 'pending')
        self.assertEqual(self.count('service_requests'), n+1)
        self.assertEqual(records.request(r.request_id, Response()), r)
        updated = service.update_request(r.request_id, service.RequestPatch(requested_capacity=5, priority='urgent'), Response())
        self.assertEqual((updated.requested_capacity, updated.priority, updated.created_at), (5, 'urgent', r.created_at))
        self.assertEqual(records.request(r.request_id, Response()), updated)
        cancelled = service.update_request(r.request_id, service.RequestPatch(status='cancelled'), Response())
        self.assertEqual(cancelled.status, 'cancelled')
        self.assertEqual(self.count('audit_logs'), a+3)
        self.reject(409, lambda: service.update_request(r.request_id, service.RequestPatch(status='pending'), Response()))
        self.assertEqual(records.request(r.request_id, Response()), cancelled)

    def test_validation_and_missing(self):
        n, a = self.count('service_requests'), self.count('audit_logs')
        for key, value in [('requested_capacity', 0), ('requested_capacity', 1.5), ('requested_capacity', True), ('service_type', 'invalid'), ('priority','invalid')]:
            with self.assertRaises(ValidationError):
                service.RequestCreate(**dict(self.payload, **{key: value}))
        for values in ({}, {'requested_capacity':None}, {'status':'assigned'}):
            with self.assertRaises(ValidationError): service.RequestPatch(**values)
        self.reject(422, lambda: service.create_request(service.RequestCreate(**dict(self.payload, community_id='missing')), Response()))
        self.reject(422, lambda: service.create_request(service.RequestCreate(**dict(self.payload, service_type='crisis_support')), Response()))
        self.reject(404, lambda: service.update_request('missing', service.RequestPatch(requested_capacity=2), Response()))
        self.assertEqual((self.count('service_requests'), self.count('audit_logs')), (n,a))

    def test_linked_records_and_atomic_rollback(self):
        r = self.create()
        # A linked operational event is enough to block ordinary edits.
        with transaction(self.path) as c:
            c.execute('''INSERT INTO operational_events(event_id,event_type,event_source,request_id,priority,event_description,occurred_at,recorded_at,processing_status) VALUES ('stage8-test-event','request_created','simulation',?,'routine','Test event',?,?,'pending')''', (r.request_id, service.now(), service.now()))
        self.reject(409, lambda: service.update_request(r.request_id, service.RequestPatch(requested_capacity=8), Response()))
        self.assertEqual(records.request(r.request_id, Response()), r)
        n, a = self.count('service_requests'), self.count('audit_logs')
        with patch.object(service, 'audit', side_effect=sqlite3.IntegrityError('test audit failure')), patch.object(service.logger,'exception'):
            self.reject(409, self.create)
        self.assertEqual((self.count('service_requests'),self.count('audit_logs')), (n,a))
        with connection(self.path, readonly=True) as c:
            self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok')
            self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])

if __name__ == '__main__': unittest.main()
