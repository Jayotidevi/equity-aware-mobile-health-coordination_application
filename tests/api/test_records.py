"""Essential Stage 7 API tests: actual baseline reads and isolated error cases."""
import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi import HTTPException, Response
from backend import records
from backend.database import DATABASE, connection
from backend.main import app

class RecordsTests(unittest.TestCase):
    def test_routes_and_models(self):
        paths = app.openapi()['paths']
        for path in ('/api/communities','/api/communities/{community_id}','/api/service-categories','/api/requests','/api/requests/{request_id}','/api/units','/api/units/{unit_id}','/api/dashboard'):
            self.assertIn('get', paths[path])
        response = Response()
        communities = records.communities(response)
        requests = records.requests(response)
        units = records.units(response)
        categories = records.service_categories(response)
        with connection(DATABASE, readonly=True) as c:
            self.assertEqual(len(communities), c.execute('SELECT count(*) FROM communities').fetchone()[0])
            self.assertEqual(len(requests), c.execute('SELECT count(*) FROM service_requests').fetchone()[0])
            self.assertEqual(len(units), c.execute('SELECT count(*) FROM mobile_units').fetchone()[0])
            self.assertEqual(sum(len(u.capabilities) for u in units), c.execute('SELECT count(*) FROM unit_capabilities').fetchone()[0])
        self.assertEqual(len(categories), 5)
        self.assertEqual(response.headers['Cache-Control'], 'no-store')
        self.assertTrue(all(isinstance(c.is_synthetic,bool) for c in communities))
        self.assertTrue(all(r.service_type in categories for r in requests))
        self.assertTrue(all(u.available_capacity == 0 for u in units if u.status != 'available'))
        for items, detail, key in ((communities, records.community, 'community_id'), (requests, records.request, 'request_id'), (units, records.unit, 'unit_id')):
            self.assertTrue(items)
            self.assertEqual(detail(getattr(items[0], key), Response()), items[0])
        print(f'Actual records: {len(communities)} communities, {len(requests)} requests, {len(units)} units, {sum(len(u.capabilities) for u in units)} capabilities')

    def test_not_found(self):
        for detail in (records.community, records.request, records.unit):
            with self.assertRaises(HTTPException) as exc:
                detail("' OR 1=1 --", Response())
            self.assertEqual(exc.exception.status_code, 404)

    def test_capacity_unknown_and_database_unavailable(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / 'copy.sqlite3'
            with connection(DATABASE, readonly=True) as source:
                with closing(sqlite3.connect(copy)) as dest:
                    source.backup(dest)
            with closing(sqlite3.connect(copy)) as c:
                row = c.execute("SELECT unit_id FROM mobile_units WHERE status='available' ORDER BY unit_id LIMIT 1").fetchone()
                self.assertIsNotNone(row)
                uid = row[0]
                c.execute('DELETE FROM unit_capacity_periods WHERE unit_id=? AND period_date=?',(uid, records.planning_date()))
                c.commit()
            with patch.object(records, 'DATABASE', copy):
                item = records.unit(uid, Response())
                self.assertEqual(item.capacity_state, 'missing')
                self.assertIsNone(item.available_capacity)
                self.assertIsNone(item.capacity_period)
            with patch.object(records, 'DATABASE', Path(directory)/'missing.sqlite3'), patch.object(records.logger,'exception'):
                with self.assertRaises(HTTPException) as exc:
                    records.units(Response())
                self.assertEqual(exc.exception.status_code,503)

if __name__ == '__main__':
    unittest.main()
