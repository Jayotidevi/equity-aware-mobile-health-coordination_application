"""Initialize the version-1 research simulation database, without overwriting data.
Run from the project root: python scripts/initialize_database.py
Uses only Python's standard library. The manifest-pinned mixed dataset is the default.
"""
import csv
import hashlib
import io
import json
import os
import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_SHA = '908f45e93457aa1cbf703b0b3b5e266446ff987c043eef7c1ee8c4162223c018'
MANIFEST_SHA = 'e4d85eae62564d6fe13c7f28098f33c5a5da162809d13445cc65835dc6df8f73'
SERVICES = ('general_health','preventive_screening','vaccination','mental_health_support','crisis_support')
SOURCES = {
    'communities': ('data/processed/communities.csv',20),
    'historical_demand': ('data/synthetic/historical_demand.csv',36500),
    'mobile_units': ('data/synthetic/mobile_units.csv',10),
    'service_requests': ('data/synthetic/service_requests.csv',100),
    'travel_matrix': ('data/synthetic/travel_matrix.csv',400),
}

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def connect(path):
    conn = sqlite3.connect(path, isolation_level=None, timeout=5)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    conn.execute('PRAGMA recursive_triggers=ON')
    conn.execute('PRAGMA synchronous=FULL')
    conn.execute('PRAGMA busy_timeout=5000')
    return conn

def load_sources(root, manifest):
    entries = {entry['path']: entry for entry in manifest['data_modes']['mixed_public_synthetic']['files']}
    result = {}
    for table,(relative,count) in SOURCES.items():
        raw = (root/relative).read_bytes()
        entry = entries[relative]
        require(sha(raw)==entry['sha256'], f'Source fingerprint mismatch: {relative}')
        require(len(raw)==entry['size_bytes'], f'Source size mismatch: {relative}')
        reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline=''))
        require(reader.fieldnames==entry['columns'], f'Source header mismatch: {relative}')
        rows = list(reader)
        require(len(rows)==count==entry['records'], f'Source record count mismatch: {relative}')
        require(all(None not in row and None not in row.values() for row in rows),f'Malformed CSV: {relative}')
        result[table]=rows
        print(f'Source validated: {relative} ({count:,} rows)')
    return result

def typed_rows(conn, table, rows):
    info = list(conn.execute(f'PRAGMA table_info({table})'))
    columns = [r['name'] for r in info]
    converted = []
    for row in rows:
        require(set(row)==set(columns),f'Unexpected columns in {table}')
        record=[]
        for col in info:
            value=row[col['name']]
            if value=='' and not col['notnull']:
                value=None
            elif col['type']=='INTEGER':
                if table == "communities" and str(value).strip().lower() in ("true", "false"):
                    value = int(str(value).strip().lower() == "true")
                else:
                    value = int(value)
            elif col['type']=='REAL':
                value=float(value)
            record.append(value)
        converted.append(tuple(record))
    return columns,converted

def insert_rows(conn,table,columns,rows):
    names=','.join('"'+c+'"' for c in columns)
    placeholders=','.join('?' for _ in columns)
    conn.executemany(f'INSERT INTO {table} ({names}) VALUES ({placeholders})',rows)
    actual=[tuple(r) for r in conn.execute(f'SELECT {names} FROM {table}')]
    # Nullable columns can contain None; compare by a deterministic representation.
    require(sorted(map(repr,actual))==sorted(map(repr,rows)),f'Imported content mismatch: {table}')

def check_database(conn,expected):
    for table,count in expected.items():
        require(conn.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]==count,f'Count mismatch: {table}')
    for kind,count in [('table',21),('index',65),('trigger',72)]:
        require(conn.execute('SELECT COUNT(*) FROM sqlite_master WHERE type=?',(kind,)).fetchone()[0]==count,f'Unexpected {kind} inventory')
    require(conn.execute('PRAGMA user_version').fetchone()[0]==1,'Schema version mismatch')
    require(not conn.execute('PRAGMA foreign_key_check').fetchall(),'Foreign-key integrity failed')
    require([tuple(r) for r in conn.execute('PRAGMA integrity_check')]==[('ok',)],'Database integrity failed')

def initialize(root):
    root=root.resolve()
    runtime=root/'db/runtime'
    target=runtime/'mobile_health.sqlite3'
    require(runtime.is_dir(),'Runtime directory missing')
    require(not any(runtime.iterdir()),'Runtime directory is not empty; refusing to overwrite or disturb existing data')
    schema=(root/'db/schema.sql').read_bytes()
    manifest_raw=(root/'data/manifest.json').read_bytes()
    require(sha(schema)==SCHEMA_SHA,'Unexpected canonical schema version')
    require(sha(manifest_raw)==MANIFEST_SHA,'Unexpected dataset manifest')
    manifest=json.loads(manifest_raw)
    rows=load_sources(root,manifest)
    # Planning epoch comes from the approved simulation configuration, not wall-clock date.
    relative='data/config/operational_constraints.json'
    config_raw=(root/relative).read_bytes()
    entries={entry['path']:entry for entry in manifest['data_modes']['mixed_public_synthetic']['files']}
    require(sha(config_raw)==entries[relative]['sha256'],'Operational configuration fingerprint mismatch')
    day=json.loads(config_raw)['planning']['simulation_start']
    require(day=='2026-01-01','Unexpected simulation start date')
    now=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    expected={'communities':20,'service_categories':5,'historical_demand':36500,'mobile_units':10,'unit_capabilities':24,'service_requests':100,'travel_matrix':400,'unit_capacity_periods':10,'schema_migrations':1,'audit_logs':1}
    # Build in a private temporary directory on the same volume. Publish only after validation.
    with tempfile.TemporaryDirectory(prefix='.initializing_',dir=runtime) as folder:
        staging=Path(folder)/'mobile_health.sqlite3'
        with closing(connect(staging)) as conn:
            require(conn.execute('PRAGMA journal_mode=WAL').fetchone()[0].lower()=='wal','WAL unavailable')
            conn.executescript(schema.decode('utf-8'))
            conn.execute('BEGIN IMMEDIATE')
            try:
                insert_rows(conn,'service_categories',['service_type'],[(s,) for s in SERVICES])
                for table in ('communities','historical_demand','mobile_units','service_requests','travel_matrix'):
                    if table=='mobile_units':
                        capabilities=[]
                        for row in rows[table]:
                            values=json.loads(row.pop('capabilities'))
                            require(isinstance(values,list) and len(values)==len(set(values)) and all(v in SERVICES for v in values),'Invalid unit capability list')
                            capabilities.extend((row['unit_id'],v) for v in values)
                    columns,converted=typed_rows(conn,table,rows[table])
                    insert_rows(conn,table,columns,converted)
                    if table=='mobile_units':
                        insert_rows(conn,'unit_capabilities',['unit_id','service_type'],capabilities)
                units=conn.execute('SELECT unit_id,capacity,remaining_capacity,status FROM mobile_units').fetchall()
                require(sum(r['capacity'] for r in units)==330,'Unexpected nominal capacity')
                require(sum(r['remaining_capacity'] for r in units)==275,'Unexpected baseline available capacity')
                require(all(r['remaining_capacity']==(r['capacity'] if r['status']=='available' else 0) for r in units),'Unexpected initial capacity state')
                insert_rows(conn,'unit_capacity_periods',['unit_id','period_date','total_capacity','reserved_capacity','consumed_capacity','created_at','updated_at'],[(r['unit_id'],day,r['capacity'],0,0,now,now) for r in units])
                conn.execute('INSERT INTO schema_migrations VALUES (?,?,?,?)',(1,'initial_schema_v1',SCHEMA_SHA,now))
                conn.execute('PRAGMA user_version=1')
                conn.execute('''INSERT INTO audit_logs (audit_id,correlation_id,action_type,actor_type,actor_id,entity_type,entity_id,outcome,input_snapshot_json,resulting_state_json,configuration_fingerprint,message,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',('INIT-001','INIT-001','database_initialization','system','database_initializer','database','mobile_health.sqlite3','success',json.dumps({'dataset_manifest_sha256':MANIFEST_SHA,'schema_sha256':SCHEMA_SHA,'simulation_date':day}),json.dumps({'table_counts':expected,'baseline_records':37059}),sha(config_raw),'Initialized research simulation database from validated baseline',now))
                all_tables={r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                expected.update({table:0 for table in all_tables-set(expected)})
                check_database(conn,expected)
                conn.commit()
            except BaseException:
                conn.rollback()
                raise
            require(conn.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()[0]==0,'WAL checkpoint failed')
        # Verify durable state through a fresh connection before publishing.
        with closing(connect(staging)) as conn:
            check_database(conn,expected)
            require(conn.execute('PRAGMA journal_mode').fetchone()[0]=='wal','WAL persistence failed')
        require(not any(p.exists() for p in (Path(str(staging)+'-wal'),Path(str(staging)+'-shm'))),'Uncheckpointed WAL artifacts')
        # Hard-link creation is atomic and refuses an existing destination on NTFS/POSIX.
        os.link(staging,target)
    for table,count in sorted(expected.items()):
        print(f'{table}: {count:,}')
    print('Baseline imported records: 37,059')
    print('Capacity periods: 10; initial nominal capacity: 330; available: 275')
    print('Simulation start:',day)
    print('Schema migration version: 1')
    print('Total initial records:',sum(expected.values()))
    print('Foreign-key and database integrity: PASS')
    print('Durable reopen verification: PASS')
    print('Production runtime database:',target)
    print('Database initialization and dataset import: PASS')

if __name__=='__main__':
    initialize(Path.cwd())
