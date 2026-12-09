"""Read-only dashboard API for the local operational simulation."""
from datetime import datetime, timezone
import logging
import sqlite3
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response
from .database import DATABASE, connection
from .records import router, planning_date

from .unit_service import router as unit_router

app = FastAPI(title="Mobile Health Coordination", version="0.1.0")
logger = logging.getLogger(__name__)
app.include_router(router)
app.include_router(unit_router)
from .request_service import router as request_router
app.include_router(request_router)
from .matching_service import router as matching_router
app.include_router(matching_router)


def dashboard_summary(path: Path, day: str):
    """All aggregates use one consistent, read-only database snapshot."""
    with connection(path, readonly=True) as c:
        c.execute("BEGIN")
        def scalar(sql, params=()):
            return c.execute(sql, params).fetchone()[0]
        def grouped(sql, params=()):
            return [dict(row) for row in c.execute(sql, params)]

        units = grouped("""SELECT u.unit_id, u.status, u.capacity, u.remaining_capacity,
                          p.total_capacity-p.reserved_capacity-p.consumed_capacity AS period_remaining
                          FROM mobile_units u LEFT JOIN unit_capacity_periods p
                          ON p.unit_id=u.unit_id AND p.period_date=? ORDER BY u.unit_id""", (day,))
        available = [u for u in units if u["status"] == "available"]
        missing = sum(u["period_remaining"] is None for u in available)
        inconsistent = sum(u["period_remaining"] is not None and u["remaining_capacity"] != u["period_remaining"] for u in available)
        capacity = None if missing or inconsistent else sum(u["period_remaining"] for u in available)
        result = {
            "simulation_date": day,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "community_count": scalar("SELECT COUNT(*) FROM communities"),
            "request_count": scalar("SELECT COUNT(*) FROM service_requests"),
            "pending_requests": scalar("SELECT COUNT(*) FROM service_requests WHERE status='pending'"),
            "unit_count": len(units), "available_units": len(available),
            "available_capacity": capacity, "missing_capacity_periods": missing,
            "inconsistent_capacity_periods": inconsistent,
            "requests_by_service": grouped("""SELECT s.service_type, COUNT(r.request_id) AS count
                       FROM service_categories s LEFT JOIN service_requests r ON s.service_type=r.service_type
                       GROUP BY s.service_type ORDER BY s.service_type"""),
            "units_by_status": [{"status": status, "count": sum(u["status"] == status for u in units)}
                                for status in ("available", "deployed", "maintenance", "unavailable")],
            "active_assignments": scalar("SELECT COUNT(*) FROM assignments WHERE status IN ('confirmed','in_progress')"),
            "allocation_runs": scalar("SELECT COUNT(*) FROM allocation_runs"),
            "requests_in_review": scalar("SELECT COUNT(*) FROM service_requests WHERE status='review'"),
        }
        c.rollback()
    return result


@app.get("/api/health")
def health(response: Response):
    response.headers["Cache-Control"] = "no-store"
    try:
        with connection(DATABASE, readonly=True) as c:
            c.execute("SELECT 1 FROM communities LIMIT 1").fetchone()
        return {"status": "ok", "mode": "simulation", "database": "readable"}
    except (OSError, sqlite3.Error, RuntimeError):
        logger.exception("Database health check failed")
        raise HTTPException(503, "Simulation database unavailable") from None


@app.get("/api/dashboard")
def dashboard(response: Response):
    response.headers["Cache-Control"] = "no-store"
    try:
        return dashboard_summary(DATABASE, planning_date())
    except (OSError, sqlite3.Error, RuntimeError, ValueError, KeyError):
        logger.exception("Dashboard data unavailable")
        raise HTTPException(503, "Dashboard data unavailable") from None

