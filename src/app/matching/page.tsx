"use client";
import { useEffect, useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import type { Community, ServiceRequest, MatchResult, MatchCandidate } from "@/lib/models";

const label = (s: string) => s.replaceAll("_", " ").replace(/^./, c => c.toUpperCase());
const message = (e: unknown) => e instanceof Error ? e.message : "Matching unavailable";
type Data = { requests: ServiceRequest[]; communities: Community[]; day: string };

function ResultsTable({ candidates, title }: { candidates: MatchCandidate[]; title: string }) {
  return <section className="panel"><h2>{title} ({candidates.length})</h2>
    {candidates.length === 0 ? <p className="muted">No units in this group.</p> : <div className="request-table-wrap"><table className="request-table"><thead><tr>{["Unit", "Location", "Capabilities", "Status", "Available capacity", "Capability check", "Availability check", "Capacity check", "Explanation"].map(s => <th scope="col" key={s}>{s}</th>)}</tr></thead>
      <tbody>{candidates.map(c => <tr key={c.unit.unit_id}><td>{c.unit.unit_name}<br/>{c.unit.unit_id}</td><td>{c.unit.community_id}</td><td>{c.unit.capabilities.map(label).join(", ") || "None"}</td><td>{label(c.unit.status)}</td><td>{c.unit.available_capacity ?? "Unknown"}</td><td>{c.capability_ok ? "Pass" : "Fail"}</td><td>{c.availability_ok ? "Pass" : "Fail"}</td><td>{c.capacity_ok ? "Pass" : c.unit.capacity_state !== "consistent" ? "Unknown" : "Fail"}</td><td>{c.reasons.join(" ")}</td></tr>)}</tbody></table></div>}
  </section>;
}

export default function Page() {
  const [data, setData] = useState<Data | null>(null);
  const [requestId, setRequestId] = useState("");
  const [revision, setRevision] = useState(0);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [loadError, setLoadError] = useState("");
  const [error, setError] = useState("");
  const [result, setResult] = useState<MatchResult | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    Promise.all([api.requests(controller.signal), api.communities(controller.signal), api.dashboard(controller.signal)])
      .then(([requests, communities, summary]) => { if (!controller.signal.aborted) { setData({ requests, communities, day: summary.simulation_date }); setLoadError(""); } })
      .catch(e => { if (!controller.signal.aborted) setLoadError(message(e)); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [revision]);
  function refresh() { setResult(null); setError(""); setLoading(true); setLoadError(""); setRevision(n => n + 1); }
  const pending = data?.requests.filter(r => r.status === "pending") ?? [];
  const selected = pending.find(r => r.request_id === requestId);
  const community = (id: string) => data?.communities.find(c => c.community_id === id)?.community_name ?? id;
  async function run(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); if (!selected || !data || loading || running || loadError) return;
    setRunning(true); setError(""); setResult(null);
    try { setResult(await api.match({ request_id: selected.request_id, planning_date: data.day })); }
    catch(e) { setError(message(e)); }
    finally { setRunning(false); }
  }
  return <section className="page-content">
    <div className="page-heading"><div><p className="eyebrow">Operations · Simulation</p><h1>Intelligent Matching</h1><p className="intro">Find eligible mobile units using service capability, availability and available capacity.</p></div><button className="button" disabled={loading || running} onClick={refresh}>Refresh data</button></div>
    {loading && <p role="status" className="panel">Loading requests…</p>}
    {loadError && <p className="panel error" role="alert">{loadError} <button className="button" onClick={refresh}>Retry</button></p>}
    {data && <div className="dashboard">
      <section className="panel"><h2>Matching input</h2><p className="muted">Planning date: {data.day} · Recommendations only; no assignment or capacity reservation.</p>
        <form onSubmit={run}><fieldset className="request-fields" disabled={loading || running || !!loadError}>
          <label>Pending service request<select required value={selected?.request_id ?? ""} onChange={e => {setRequestId(e.target.value);setResult(null);setError("");}}><option value="">Select request</option>{pending.map(r => <option key={r.request_id} value={r.request_id}>{r.request_id} · {r.community_id} · {label(r.service_type)} · Capacity {r.requested_capacity} · {label(r.priority)}</option>)}</select></label>
          <div className="request-actions"><button type="submit" className="button" disabled={!selected}>{running ? "Evaluating…" : "Run matching"}</button></div>
        </fieldset></form>
        {!pending.length && <p>No pending requests available. Create a request on the Service Requests page.</p>}
        {selected && <dl className="stats-list"><div><dt>Community</dt><dd>{selected.community_id} · {community(selected.community_id)}</dd></div><div><dt>Service</dt><dd>{label(selected.service_type)}</dd></div><div><dt>Required capacity</dt><dd>{selected.requested_capacity}</dd></div><div><dt>Priority</dt><dd>{label(selected.priority)}</dd></div></dl>}
        {error && <p className="request-error" role="alert">{error}</p>}
      </section>
      {result && <><section className="panel" aria-live="polite"><h2>{result.outcome === "matched" ? "Eligible units found" : "No feasible match"}</h2><p>Request {result.request.request_id} · {label(result.request.service_type)} · Required capacity {result.request.requested_capacity} · {label(result.request.priority)}</p><p>{result.eligible_units.length} eligible of {result.eligible_units.length + result.rejected_units.length} evaluated units. Ordered by unit ID, not ranked.</p><p className="muted">Evaluated: {new Date(result.evaluated_at).toLocaleString()} · Simulation date: {result.planning_date}</p>{result.human_review_required && <p className="warning">Human review required before any authorization. This is not clinical triage.</p>}<p className="muted">Results reflect a point-in-time snapshot. Eligibility must be rechecked before future authorization. No capacity reserved.</p></section>
      <ResultsTable candidates={result.eligible_units} title="Eligible candidates"/><ResultsTable candidates={result.rejected_units} title="Excluded candidates and reasons"/></>}
    </div>}
  </section>;
}
