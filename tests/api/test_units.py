"""Stage 9 integration tests; all writes use isolated database snapshots."""
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from fastapi import HTTPException, Response
from pydantic import ValidationError
from backend import unit_service as service, records
from backend.database import DATABASE, connection, transaction
from backend.main import app

class UnitTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)/'test.sqlite3'
        with connection(DATABASE, readonly=True) as source, closing(sqlite3.connect(self.path)) as dest:
            source.backup(dest); dest.execute('PRAGMA journal_mode=WAL')
        for module in (service, records):
            p = patch.object(module,'DATABASE',self.path); p.start(); self.addCleanup(p.stop)
        with connection(self.path, readonly=True) as c:
            self.communities = [r[0] for r in c.execute('SELECT community_id FROM communities ORDER BY community_id')]
        self.payload = dict(unit_name='Unit integration test',community_id=self.communities[0],capabilities=['general_health'],capacity=12,status='available')
    def create(self):
        return service.create_unit(service.UnitCreate(**self.payload),Response())
    def change(self,id,**kwargs):
        return service.update_unit(id,service.UnitPatch(**kwargs),Response())
    def get(self,id):
        return records.unit(id,Response())
    def reject(self,code,fn):
        with self.assertRaises(HTTPException) as e: fn()
        self.assertEqual(e.exception.status_code,code)
    def test_create_edit_retrieve(self):
        self.assertIn('post', app.openapi()['paths']['/api/units'])
        self.assertIn('patch', app.openapi()['paths']['/api/units/{unit_id}'])
        u=self.create(); self.assertEqual(self.get(u.unit_id),u)
        self.assertEqual(u.available_capacity,12)
        v=self.change(u.unit_id,capacity=15,community_id=self.communities[-1],capabilities=['vaccination','general_health'],status='maintenance')
        self.assertEqual(v.capacity_period.total_capacity,15); self.assertEqual(v.available_capacity,0)
        self.assertEqual(v.community_id,self.communities[-1]); self.assertEqual(v.capabilities,['general_health','vaccination'])
        v=self.change(u.unit_id,status='available'); self.assertEqual(v.available_capacity,15); self.assertEqual(self.get(u.unit_id),v)
        with connection(self.path,readonly=True) as c:
            self.assertEqual(c.execute("SELECT count(*) FROM audit_logs WHERE entity_type='mobile_units' AND entity_id=? AND outcome='success'",(u.unit_id,)).fetchone()[0],3)
            self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok'); self.assertFalse(c.execute('PRAGMA foreign_key_check').fetchall())
    def test_validation_and_missing(self):
        for fields in (dict(capacity=0),dict(capacity=True),dict(capabilities=[]),dict(capabilities=['bad']),dict(status='deployed')):
            with self.assertRaises(ValidationError): service.UnitCreate(**dict(self.payload,**fields))
        for fields in (dict(unit_name='  '),dict(community_id='MISSING-COMMUNITY'),dict(capabilities=['general_health','general_health'])):
            self.reject(422,lambda:service.create_unit(service.UnitCreate(**dict(self.payload,**fields)),Response()))
        self.reject(404,lambda:self.change('MISSING-UNIT',capacity=1))
    def test_ledger_history_and_atomic_rollback(self):
        u=self.create(); day=u.planning_date.isoformat()
        with transaction(self.path) as c:
            c.execute('UPDATE unit_capacity_periods SET reserved_capacity=1 WHERE unit_id=? AND period_date=?',(u.unit_id,day))
            c.execute('UPDATE mobile_units SET remaining_capacity=11 WHERE unit_id=?',(u.unit_id,))
        before=self.get(u.unit_id); self.reject(409,lambda:self.change(u.unit_id,capacity=10)); self.assertEqual(self.get(u.unit_id),before)
        historical=self.create()
        with transaction(self.path) as c:
            c.execute("""INSERT INTO operational_events (event_id,event_type,event_source,unit_id,priority,event_description,occurred_at,recorded_at,processing_status) VALUES ('STAGE9-TEST-EVENT','unit_status_changed','simulation',?,'routine','Test history',?,?,'pending')""", (historical.unit_id,service.now(),service.now()))
        self.reject(409,lambda:self.change(historical.unit_id,capabilities=['vaccination']))
        self.assertEqual(self.get(historical.unit_id),historical)
        v=self.create()
        with transaction(self.path) as c:
            c.execute("CREATE TRIGGER test_reject_unit_audit BEFORE INSERT ON audit_logs WHEN NEW.entity_type='mobile_units' BEGIN SELECT RAISE(ABORT,'test audit failure'); END")
        self.reject(409,lambda:self.change(v.unit_id,capacity=20,capabilities=['vaccination'],status='unavailable'))
        self.assertEqual(self.get(v.unit_id),v)
        with connection(self.path,readonly=True) as c:
            self.assertEqual(c.execute("SELECT count(*) FROM audit_logs WHERE entity_id=?",(v.unit_id,)).fetchone()[0],1)
