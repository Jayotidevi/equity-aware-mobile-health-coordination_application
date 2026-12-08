"""Integration tests against a disposable snapshot; never write to the source database."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from backend.database import DATABASE, connection, transaction
from backend.persistence import authorize, change_assignment, Rejected, now
from backend.recovery import backup, recover

class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'test.sqlite3'
        backup(DATABASE,self.path)
        with transaction(self.path) as c:
            u=c.execute("SELECT u.unit_id,u.community_id,p.period_date FROM mobile_units u JOIN unit_capacity_periods p USING(unit_id) WHERE u.status='available' AND u.remaining_capacity>=4 ORDER BY u.unit_id LIMIT 1").fetchone()
            self.unit,self.community,self.day=u
            self.service=c.execute('SELECT service_type FROM unit_capabilities WHERE unit_id=? ORDER BY service_type LIMIT 1',(self.unit,)).fetchone()[0]
            other=c.execute('SELECT service_type FROM service_categories WHERE service_type NOT IN (SELECT service_type FROM unit_capabilities WHERE unit_id=?) LIMIT 1',(self.unit,)).fetchone()
            self.other=other[0]
            for rid,service,priority,capacity in [('TEST-R1',self.service,'routine',2),('TEST-R2',self.service,'routine',2),('TEST-BAD',self.other,'routine',1),('TEST-URG',self.service,'urgent',1),('TEST-LARGE',self.service,'routine',100000)]:
                c.execute('INSERT INTO service_requests VALUES (?,?,?,?,?,?,?)',(rid,self.community,service,capacity,priority,now(),'pending'))
    def auth(self,r='TEST-R1',**kwargs):
        return authorize(r,self.unit,self.day,'test-coordinator','test approval',path=self.path,**kwargs)
    def change(self,a,op,amount=0):
        return change_assignment(a['assignment_id'],op,'test-coordinator','test operation',amount=amount,path=self.path)
    def state(self):
        with connection(self.path,readonly=True) as c:
            return tuple(c.execute('SELECT reserved_capacity,consumed_capacity FROM unit_capacity_periods WHERE unit_id=? AND period_date=?',(self.unit,self.day)).fetchone())+tuple(c.execute('SELECT remaining_capacity FROM mobile_units WHERE unit_id=?',(self.unit,)).fetchone())
    def count(self,outcome):
        with connection(self.path,readonly=True) as c:
            return c.execute("SELECT count(*) FROM audit_logs WHERE actor_id='test-coordinator' AND outcome=?",(outcome,)).fetchone()[0]
    def test_reserve_consume_complete(self):
        r,c,m=self.state(); a=self.auth()
        self.assertEqual(self.state(),(r+2,c,m-2))
        self.change(a,'consume',1); self.assertEqual(self.state(),(r+1,c+1,m-2))
        self.change(a,'consume',1); self.change(a,'complete')
        self.assertEqual(self.state(),(r,c+2,m-2)); self.assertEqual(self.count('success'),4)
        with connection(self.path,readonly=True) as db:
            self.assertEqual(db.execute("SELECT status FROM service_requests WHERE request_id='TEST-R1'").fetchone()[0],'completed')
            self.assertFalse(db.execute('PRAGMA foreign_key_check').fetchall())
    def test_cancel_partial_and_full(self):
        initial=self.state(); a=self.auth(); self.change(a,'cancel'); self.assertEqual(self.state(),initial)
        a=self.auth(); self.change(a,'consume',1); self.change(a,'cancel')
        self.assertEqual(self.state(),(initial[0],initial[1]+1,initial[2]-1))
        with connection(self.path,readonly=True) as db:
            self.assertEqual(db.execute("SELECT status FROM service_requests WHERE request_id='TEST-R1'").fetchone()[0],'review')
    def test_rejections(self):
        initial=self.state()
        for rid in ('TEST-BAD','TEST-URG','TEST-LARGE','missing'):
            with self.assertRaises(Rejected): self.auth(rid)
            self.assertEqual(self.state(),initial)
        a=self.auth(); reserved=self.state()
        with self.assertRaises(Rejected): self.auth()
        with self.assertRaises(Rejected): self.change(a,'consume',3)
        with self.assertRaises(Rejected): self.change(a,'complete')
        self.assertEqual(self.state(),reserved); self.assertEqual(self.count('rejected'),7)
    def test_atomic_rollback_on_audit_failure(self):
        initial=self.state()
        with transaction(self.path) as c:
            c.execute("CREATE TRIGGER test_reject_success BEFORE INSERT ON audit_logs WHEN NEW.actor_id='test-coordinator' AND NEW.outcome='success' BEGIN SELECT RAISE(ABORT,'injected failure'); END")
        with self.assertRaises(sqlite3.IntegrityError): self.auth(assignment_id='TEST-A')
        self.assertEqual(self.state(),initial); self.assertEqual(self.count('failure'),1)
        with connection(self.path,readonly=True) as c:
            self.assertIsNone(c.execute("SELECT 1 FROM assignments WHERE assignment_id='TEST-A'").fetchone())
            self.assertEqual(c.execute("SELECT status FROM service_requests WHERE request_id='TEST-R1'").fetchone()[0],'pending')
    def test_backup_recovery_and_no_overwrite(self):
        a=self.auth(); snap=self.path.parent/'backup.sqlite3'; restored=self.path.parent/'restored.sqlite3'
        backup(self.path,snap); recover(snap,restored)
        with connection(restored,readonly=True) as c:
            self.assertEqual(c.execute('SELECT status FROM assignments WHERE assignment_id=?',(a['assignment_id'],)).fetchone()[0],'confirmed')
            self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok')
        with self.assertRaises(FileExistsError): recover(snap,self.path)
    def test_connection_settings(self):
        with connection(self.path) as c:
            for pragma,value in [('foreign_keys',1),('recursive_triggers',1),('synchronous',2),('busy_timeout',5000),('journal_mode','wal')]:
                self.assertEqual(c.execute('PRAGMA '+pragma).fetchone()[0],value)
        with self.assertRaises(FileNotFoundError):
            with connection(self.path.parent/'missing.sqlite3'): pass

if __name__=='__main__': unittest.main()
