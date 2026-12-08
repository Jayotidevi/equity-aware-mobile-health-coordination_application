"""Simulation-only routine assignment persistence; no clinical or autonomous authorization."""
from datetime import datetime, timezone
import json
import sqlite3
from uuid import uuid4
from .database import DATABASE, transaction

class Rejected(ValueError):
    pass

def require(condition, message):
    if not condition:
        raise Rejected(message)

def now():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

def audit(c, correlation, action, actor, entity, outcome, inputs, message, before=None, after=None):
    c.execute('''INSERT INTO audit_logs (audit_id,correlation_id,action_type,actor_type,actor_id,entity_type,entity_id,outcome,input_snapshot_json,previous_state_json,resulting_state_json,message,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
              (uuid4().hex,correlation,action,'simulation',actor,'assignments',entity,outcome,json.dumps(inputs),json.dumps(before) if before is not None else None,json.dumps(after) if after is not None else None,message,now()))

def _operation(path, action, actor, entity, inputs, work):
    require(isinstance(actor,str) and bool(actor.strip()), 'Simulation actor required')
    require(isinstance(entity,str) and bool(entity.strip()), 'Assignment identifier required')
    correlation=uuid4().hex
    try:
        with transaction(path) as c:
            before,after=work(c)
            audit(c,correlation,action,actor,entity,'success',inputs,'Simulation operation committed',before,after)
        return after
    except (Rejected,sqlite3.Error) as exc:
        # Failure audit is deliberately outside the rolled-back transaction.
        # If the database is inaccessible, surface both failures instead of claiming an audit exists.
        try:
            with transaction(path) as c:
                audit(c,correlation,action,actor,entity,'rejected' if isinstance(exc,Rejected) else 'failure',inputs,str(exc))
        except Exception as audit_error:
            raise RuntimeError(f'Operation failed: {exc}; failure audit unavailable: {audit_error}') from exc
        raise

def _row(c, sql, args):
    row=c.execute(sql,args).fetchone()
    require(row is not None,'Referenced record not found')
    return dict(row)

def _period(c, unit, day):
    # Until daily transitions are implemented, only the initialized period is writable.
    p=_row(c,'SELECT * FROM unit_capacity_periods WHERE unit_id=? AND period_date=?',(unit,day))
    require(c.execute('SELECT count(*) FROM unit_capacity_periods WHERE unit_id=?',(unit,)).fetchone()[0]==1,'Capacity period transition not supported yet')
    return p

def _sync(c, unit, day):
    p=_period(c,unit,day)
    c.execute('''UPDATE mobile_units SET remaining_capacity=CASE WHEN status='available' THEN ? ELSE 0 END WHERE unit_id=?''',(p['total_capacity']-p['reserved_capacity']-p['consumed_capacity'],unit))

def authorize(request_id, unit_id, day, actor, reason, *, path=DATABASE, allocation_result_id=None, assignment_id=None):
    """Confirm a full routine request with explicit simulated human approval.
    Actor identity is a simulation label, not authenticated authorization.
    """
    aid=assignment_id or uuid4().hex
    inputs=dict(request_id=request_id,unit_id=unit_id,day=day,reason=reason,allocation_result_id=allocation_result_id)
    def work(c):
        require(isinstance(reason,str) and bool(reason.strip()),'Decision reason required')
        r=_row(c,'SELECT * FROM service_requests WHERE request_id=?',(request_id,))
        u=_row(c,'SELECT * FROM mobile_units WHERE unit_id=?',(unit_id,))
        p=_period(c,unit_id,day)
        require(r['priority']=='routine','Urgent/crisis requests require the future oversight workflow')
        require(r['status']=='pending','Request must be pending')
        require(u['status']=='available','Unit unavailable')
        require(c.execute('SELECT 1 FROM unit_capabilities WHERE unit_id=? AND service_type=?',(unit_id,r['service_type'])).fetchone() is not None,'Unit lacks capability')
        n=r['requested_capacity']
        require(p['total_capacity']-p['reserved_capacity']-p['consumed_capacity']>=n and u['remaining_capacity']>=n,'Insufficient capacity')
        require(not c.execute("SELECT 1 FROM assignments WHERE request_id=? AND (status IN ('confirmed','in_progress','completed') OR consumed_capacity>0)",(request_id,)).fetchone(),'Request already assigned or served')
        if allocation_result_id is not None:
            x=_row(c,'SELECT * FROM allocation_results WHERE allocation_result_id=?',(allocation_result_id,))
            used=c.execute("SELECT COALESCE(SUM(CASE WHEN status IN ('confirmed','in_progress') THEN assigned_capacity ELSE consumed_capacity END),0) FROM assignments WHERE allocation_result_id=?",(allocation_result_id,)).fetchone()[0]
            require(used+n<=x['allocated_capacity'],'Recommendation capacity exhausted')
        t=now()
        c.execute('''INSERT INTO assignments (assignment_id,request_id,unit_id,allocation_result_id,capacity_period_date,assigned_capacity,status,authorization_source,decision_reason,created_at,authorized_at,updated_at) VALUES (?,?,?,?,?,?,'confirmed','human',?,?,?,?)''',(aid,request_id,unit_id,allocation_result_id,day,n,reason,t,t,t))
        c.execute('UPDATE unit_capacity_periods SET reserved_capacity=reserved_capacity+?,updated_at=? WHERE unit_id=? AND period_date=?',(n,t,unit_id,day))
        _sync(c,unit_id,day)
        c.execute("UPDATE service_requests SET status='assigned' WHERE request_id=?",(request_id,))
        return dict(request=r,capacity=p),_row(c,'SELECT * FROM assignments WHERE assignment_id=?',(aid,))
    return _operation(path,'assignment_authorization',actor,aid,inputs,work)

def change_assignment(assignment_id, operation, actor, reason, *, amount=0, path=DATABASE):
    """Consume reserved capacity, complete fully served requests, or cancel and release unused capacity."""
    inputs=dict(operation=operation,amount=amount,reason=reason)
    def work(c):
        require(operation in ('consume','complete','cancel'),'Invalid operation')
        require(isinstance(reason,str) and bool(reason.strip()),'Decision reason required')
        a=_row(c,'SELECT * FROM assignments WHERE assignment_id=?',(assignment_id,))
        require(a['status'] in ('confirmed','in_progress'),'Assignment not active')
        require(not c.execute('SELECT 1 FROM deployment_assignments WHERE assignment_id=?',(assignment_id,)).fetchone(),'Deployment-linked changes require later coordination services')
        unit,day=a['unit_id'],a['capacity_period_date']
        p=_period(c,unit,day)
        left=a['assigned_capacity']-a['consumed_capacity']
        require(p['reserved_capacity']>=left,'Reservation ledger inconsistent')
        consumed=a['consumed_capacity']; release=0; increment=0; request_status='assigned'
        if operation=='consume':
            require(type(amount) is int and 0<amount<=left,'Invalid consumption amount')
            increment=release=amount; consumed+=amount; status='in_progress'
        elif operation=='complete':
            require(left==0,'Complete only after full consumption')
            status='completed'; request_status='completed'
        else:
            release=left; status='cancelled'; request_status='review' if consumed else 'pending'
        t=now()
        c.execute('UPDATE assignments SET status=?,consumed_capacity=?,decision_reason=?,updated_at=? WHERE assignment_id=?',(status,consumed,reason,t,assignment_id))
        c.execute('UPDATE unit_capacity_periods SET reserved_capacity=reserved_capacity-?,consumed_capacity=consumed_capacity+?,updated_at=? WHERE unit_id=? AND period_date=?',(release,increment,t,unit,day))
        _sync(c,unit,day)
        c.execute('UPDATE service_requests SET status=? WHERE request_id=?',(request_status,a['request_id']))
        return a,_row(c,'SELECT * FROM assignments WHERE assignment_id=?',(assignment_id,))
    return _operation(path,'assignment_cancellation' if operation=='cancel' else 'assignment_update',actor,assignment_id,inputs,work)
