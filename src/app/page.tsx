"use client";
import { useEffect, useState } from "react";

type Summary = {
  simulation_date: string; retrieved_at: string;
  community_count: number; request_count: number; pending_requests: number;
  unit_count: number; available_units: number; available_capacity: number | null;
  missing_capacity_periods: number; inconsistent_capacity_periods: number;
  requests_by_service: { service_type: string; count: number }[];
  units_by_status: { status: string; count: number }[];
  active_assignments: number; allocation_runs: number; requests_in_review: number;
};
type LoadState = { status: "loading" } | { status: "error"; message: string } | { status: "ready"; data: Summary };
const format = (value: number) => value.toLocaleString("en-US");
const label = (value: string) => value.replaceAll("_", " ").replace(/^./, c => c.toUpperCase());

function Metric({ name, value, note }: { name: string; value: string; note: string }) {
  return <article className="metric"><h2>{name}</h2><strong>{value}</strong><p>{note}</p></article>;
}

export default function Home() {
  const [state, setState] = useState<LoadState>({ status: "loading" });
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    const timeout = window.setTimeout(() => { controller.abort(); setState({ status: "error", message: "The backend did not respond in time. Check the backend server and retry." }); }, 10000);
    fetch("/api/dashboard", { cache: "no-store", signal: controller.signal })
      .then(async response => {
        if (!response.ok) throw new Error("Dashboard data unavailable");
        return await response.json() as Summary;
      })
      .then(data => { if (!controller.signal.aborted) setState({ status: "ready", data }); })
      .catch(() => { if (!controller.signal.aborted) setState({ status: "error", message: "Unable to retrieve dashboard data. Verify that the FastAPI server is running, then retry." }); })
      .finally(() => window.clearTimeout(timeout));
    return () => { window.clearTimeout(timeout); controller.abort(); };
  }, [revision]);
  function refresh() { setState({ status: "loading" }); setRevision(n => n + 1); }
  return <section className="page-content">
    <div className="page-heading"><div><p className="eyebrow">Operations overview</p><h1>Operational dashboard</h1><p className="intro">Current persisted simulation records and mobile unit availability.</p></div><button className="button" onClick={refresh} disabled={state.status === "loading"}>Refresh data</button></div>
    {state.status === "loading" && <p className="panel" role="status">Loading database summary…</p>}
    {state.status === "error" && <div className="panel error" role="alert"><h2>Data unavailable</h2><p>{state.message}</p><button className="button" onClick={refresh}>Retry</button></div>}
    {state.status === "ready" && <Dashboard data={state.data} />}
  </section>;
}

function Dashboard({ data }: { data: Summary }) {
  const maximum = Math.max(1, ...data.requests_by_service.map(item => item.count));
  return <div className="dashboard" aria-live="polite">
    <div className="data-info"><span>Simulation planning date: <b>{data.simulation_date}</b></span><span>Retrieved: {new Date(data.retrieved_at).toLocaleString()} (local time)</span></div>
    <div className="metric-grid">
      <Metric name="Communities" value={format(data.community_count)} note="Managed community profiles" />
      <Metric name="Pending requests" value={format(data.pending_requests)} note={`${format(data.request_count)} total requests`} />
      <Metric name="Available mobile units" value={`${format(data.available_units)} / ${format(data.unit_count)}`} note="Units marked available" />
      <Metric name="Available capacity" value={data.available_capacity === null ? "Unknown" : format(data.available_capacity)} note="Unreserved, unconsumed capacity" />
    </div>
    {data.available_capacity === null && <p className="panel warning" role="status">Capacity is not reported because {data.missing_capacity_periods} available units have no planning-period record and {data.inconsistent_capacity_periods} have inconsistent capacity records.</p>}
    <div className="detail-grid">
      <section className="panel"><h2>Service requests by category</h2><p className="muted">All stored requests, regardless of status</p>
        {data.request_count === 0 && <p>No service requests recorded.</p>}
        {data.requests_by_service.map(item => <div className="bar-row" key={item.service_type}><div><span>{label(item.service_type)}</span><b>{format(item.count)}</b></div><div className="track" aria-hidden="true"><div style={{ width: `${item.count / maximum * 100}%` }} /></div></div>)}
      </section>
      <section className="panel"><h2>Mobile unit status</h2><p className="muted">Current operational availability</p>
        {data.unit_count === 0 && <p>No mobile units recorded.</p>}
        <dl className="stats-list">{data.units_by_status.map(item => <div key={item.status}><dt>{label(item.status)}</dt><dd>{format(item.count)}</dd></div>)}</dl>
        <h2 className="subheading">Coordination overview</h2><dl className="stats-list"><div><dt>Active assignments</dt><dd>{format(data.active_assignments)}</dd></div><div><dt>Allocation runs</dt><dd>{format(data.allocation_runs)}</dd></div><div><dt>Requests in review</dt><dd>{format(data.requests_in_review)}</dd></div></dl>
      </section>
    </div>
    <p className="muted">Prediction, allocation and autonomous coordination controls are planned modules. This dashboard is read-only.</p>
  </div>;
}
