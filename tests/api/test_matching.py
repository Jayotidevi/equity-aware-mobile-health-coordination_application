"""FR-06 tests: controlled fixtures in an isolated runtime database copy."""
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from fastapi import HTTPException, Response
from pydantic import ValidationError
from backend.matching_service import match, MatchInput
from backend import records
from backend.database import DATABASE, connection, transaction
from backend.main import app

class MatchingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)/'test.sqlite3'
        with connection(DATABASE, readonly=True) as source, closing(sqlite3.connect(self.path)) as dest:
            source.backup(dest); dest.execute('PRAGMA journal_mode=WAL')
        p = patch.object(records,'DATABASE',self.path); p.start(); self.addCleanup(p.stop)
        self.day = records.planning_date()
        t = self.day+'T00:00:00Z'
        with transaction(self.path) as c:
            community = c.execute('SELECT community_id FROM communities ORDER BY community_id LIMIT 1').fetchone()[0]
            for rid,capacity,priority,status in [('TEST-MATCH',3,'routine','pending'),('TEST-URGENT',3,'urgent','pending'),('TEST-CANCELLED',3,'routine','cancelled')]:
                c.execute('INSERT INTO service_requests VALUES (?,?,?,?,?,?,?)',(rid,community,'general_health',capacity,priority,t,status))
            for uid,capability,status,capacity,ledger in [('TEST-M-OK','general_health','available',3,'ok'),('TEST-M-WRONG','vaccination','available',10,'ok'),('TEST-M-OFF','general_health','unavailable',10,'ok'),('TEST-M-LOW','general_health','available',2,'ok'),('TEST-M-MISSING','general_health','available',10,'missing'),('TEST-M-INCONSISTENT','general_health','available',10,'bad')]:
                remaining = 0 if status != 'available' else capacity-1 if ledger=='bad' else capacity
                c.execute('INSERT INTO mobile_units VALUES (?,?,?,?,?,?)',(uid,uid,community,capacity,remaining,status))
                c.execute('INSERT INTO unit_capabilities VALUES (?,?)',(uid,capability))
                if ledger != 'missing':
                    c.execute('INSERT INTO unit_capacity_periods (unit_id,period_date,total_capacity,created_at,updated_at) VALUES (?,?,?,?,?)',(uid,self.day,capacity,t,t))
            maximum = c.execute('SELECT max(capacity) FROM mobile_units').fetchone()[0]
            c.execute('INSERT INTO service_requests VALUES (?,?,?,?,?,?,?)',('TEST-NONE',community,'general_health',maximum+1,'routine',t,'pending'))
    def call(self,id='TEST-MATCH',day=None):
        return match(MatchInput(request_id=id,planning_date=day or self.day),Response()).model_dump(mode='json')
    def reject(self, code, fn):
        with self.assertRaises(HTTPException) as e: fn()
        self.assertEqual(e.exception.status_code,code)
    def dump(self):
        with connection(self.path,readonly=True) as c: return '\n'.join(c.iterdump())
    def test_three_conditions_and_read_only(self):
        self.assertIn('post', app.openapi()['paths']['/api/matching'])
        before=self.dump(); result=self.call(); self.assertEqual(result['outcome'],'matched')
        yes={v['unit']['unit_id']:v for v in result['eligible_units']}; no={v['unit']['unit_id']:v for v in result['rejected_units']}
        self.assertIn('TEST-M-OK',yes); self.assertTrue(all(v['eligible'] and v['capability_ok'] and v['availability_ok'] and v['capacity_ok'] for v in yes.values()))
        for uid,field in [('TEST-M-WRONG','capability_ok'),('TEST-M-OFF','availability_ok'),('TEST-M-LOW','capacity_ok'),('TEST-M-MISSING','capacity_ok'),('TEST-M-INCONSISTENT','capacity_ok')]:
            self.assertFalse(no[uid][field]); self.assertTrue(no[uid]['reasons'])
        self.assertEqual(list(yes),sorted(yes)); self.assertEqual(list(no),sorted(no))
        self.assertEqual(self.dump(),before)
        print('FR-06: compatible, incompatible, unavailable, insufficient, missing and inconsistent capacity: PASS')
    def test_no_match_and_current_state(self):
        before=self.dump(); r=self.call('TEST-NONE'); self.assertEqual(r['outcome'],'no_feasible_match'); self.assertEqual(r['eligible_units'],[]); self.assertEqual(self.dump(),before)
        with transaction(self.path) as c:
            c.execute("UPDATE mobile_units SET status='unavailable',remaining_capacity=0 WHERE unit_id='TEST-M-OK'")
        r=self.call(); self.assertNotIn('TEST-M-OK',[v['unit']['unit_id'] for v in r['eligible_units']])
    def test_request_validation_and_review(self):
        self.reject(409,lambda:self.call('TEST-CANCELLED'))
        self.reject(404,lambda:self.call('NONEXISTENT-REQUEST'))
        self.reject(422,lambda:self.call(day='2099-01-01'))
        with self.assertRaises(ValidationError): MatchInput() 
        r=self.call('TEST-URGENT'); self.assertTrue(r['human_review_required'])
        self.assertFalse(self.call()['human_review_required'])
