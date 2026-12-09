"use client";
import { useEffect, useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import type { Community, Priority, ServiceRequest, ServiceType, RequestInput } from "@/lib/models";

const label = (s: string) => s.replaceAll("_", " ").replace(/^./, c => c.toUpperCase());
type Data = { communities: Community[]; services: ServiceType[]; requests: ServiceRequest[] };
type Form = { community_id: string; service_type: string; requested_capacity: string; priority: Priority };
const empty: Form = { community_id: "", service_type: "", requested_capacity: "1", priority: "routine" };
const message = (error: unknown) => error instanceof Error ? error.message : "Request failed";

export default function RequestsPage() {
  const [data, setData] = useState<Data | null>(null);
  const [loadError, setLoadError] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [revision, setRevision] = useState(0);
  const [form, setForm] = useState<Form>(empty);
  const [editing, setEditing] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("all");
  const [service, setService] = useState("all");
  useEffect(() => {
    const controller = new AbortController();
    const timeout = window.setTimeout(() => { controller.abort(); setLoadError("Data retrieval timed out. Check the backend and refresh."); }, 15000);
    Promise.all([api.communities(controller.signal), api.serviceCategories(controller.signal), api.requests(controller.signal)])
      .then(([communities, services, requests]) => { if (!controller.signal.aborted) { setData({ communities, services, requests }); setLoadError(""); } })
      .catch(e => { if (!controller.signal.aborted) setLoadError(message(e)); })
      .finally(() => window.clearTimeout(timeout));
    return () => { window.clearTimeout(timeout); controller.abort(); };
  }, [revision]);
  const communityName = (id: string) => data?.communities.find(c => c.community_id === id)?.community_name ?? id;
  const visible = data?.requests.filter(r => (status === "all" || r.status === status) && (service === "all" || r.service_type === service) && `${r.request_id} ${r.community_id} ${communityName(r.community_id)} ${r.priority}`.toLowerCase().includes(search.toLowerCase())) ?? [];
  function reset() { setEditing(null); setForm(empty); setError(""); }
  function edit(r: ServiceRequest) { setEditing(r.request_id); setForm({ community_id: r.community_id, service_type: r.service_type, requested_capacity: String(r.requested_capacity), priority: r.priority }); setError(""); setNotice(""); document.getElementById("request-editor")?.scrollIntoView({ behavior: "smooth", block: "start" }); }
  function refresh() { setLoadError(""); setRevision(n => n + 1); }
  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); if (saving) return;
    setError(""); setNotice("");
    const capacity = Number(form.requested_capacity);
    if (!form.community_id || !form.service_type || !Number.isSafeInteger(capacity) || capacity < 1 || capacity > 2147483647) { setError("Select a community and service and enter a positive whole-number capacity."); return; }
    const payload: RequestInput = { community_id: form.community_id, service_type: form.service_type as ServiceType, requested_capacity: capacity, priority: form.priority };
    setSaving(true);
    try { const saved = editing ? await api.updateRequest(editing, payload) : await api.createRequest(payload);
      setNotice(`${saved.request_id} ${editing ? "updated" : "created"} successfully.`); reset(); refresh(); }
    catch (e) { setError(message(e)); } finally { setSaving(false); }
  }
  async function cancel(r: ServiceRequest) {
    if (saving || !window.confirm(`Cancel simulated request ${r.request_id}? This retains its history.`)) return;
    setSaving(true); setError(""); setNotice("");
    try { await api.updateRequest(r.request_id, { status: "cancelled" }); if (editing === r.request_id) reset(); setNotice(`${r.request_id} cancelled.`); refresh(); }
    catch (e) { setError(message(e)); } finally { setSaving(false); }
  }
  return <section className="page-content">
    <div className="page-heading"><div><p className="eyebrow">Operations · Simulation</p><h1>Service Requests</h1><p className="intro">Create and manage simulated community service needs. No patient records or live dispatch.</p></div><button className="button" onClick={refresh} disabled={saving}>Refresh data</button></div>
    {loadError && <p className="panel error" role="alert">{loadError} <button className="button" onClick={refresh}>Retry</button></p>}
    {!data && !loadError && <p className="panel" role="status">Loading requests…</p>}
    {data && <div className="dashboard">
      <section className="panel" id="request-editor"><h2>{editing ? `Edit request ${editing}` : "Create service request"}</h2><p className="muted">Priority is an operational simulation label. Urgent and crisis requests require human review before authorization.</p>
        {notice && <p role="status" className="request-notice">{notice}</p>}{error && <p role="alert" className="request-error">{error}</p>}
        <form onSubmit={save}><fieldset disabled={saving || !!loadError} className="request-fields">
          <label>Community<select required value={form.community_id} onChange={e => setForm({ ...form, community_id: e.target.value })}><option value="">Select community</option>{data.communities.map(c => <option key={c.community_id} value={c.community_id}>{c.community_id} · {c.community_name}, {c.county}</option>)}</select></label>
          <label>Service category<select required value={form.service_type} onChange={e => setForm({ ...form, service_type: e.target.value, priority: e.target.value === "crisis_support" ? "crisis" : form.priority })}><option value="">Select service</option>{data.services.map(s => <option key={s} value={s}>{label(s)}</option>)}</select></label>
          <label>Requested capacity<input required type="number" min="1" max="2147483647" step="1" value={form.requested_capacity} onChange={e => setForm({ ...form, requested_capacity: e.target.value })}/></label>
          <label>Operational priority<select value={form.priority} onChange={e => setForm({ ...form, priority: e.target.value as Priority })}>{["routine", "urgent", "crisis"].map(p => <option key={p} value={p}>{label(p)}</option>)}</select></label>
          <div className="request-actions"><button className="button" type="submit">{saving ? "Saving…" : editing ? "Save changes" : "Create request"}</button>{editing && <button className="button secondary-button" type="button" onClick={reset}>Discard edits</button>}</div>
        </fieldset></form>
      </section>
      <section className="panel"><h2>Stored service requests</h2><p className="muted">{visible.length} of {data.requests.length} records. Only pending requests without coordination history can be edited or cancelled.</p>
        <div className="request-filters"><label>Search ID, community or priority<input value={search} onChange={e => setSearch(e.target.value)} placeholder="e.g. C001"/></label><label>Status<select value={status} onChange={e => setStatus(e.target.value)}>{["all", "pending", "assigned", "review", "completed", "cancelled"].map(s => <option key={s} value={s}>{label(s)}</option>)}</select></label><label>Service<select value={service} onChange={e => setService(e.target.value)}><option value="all">All services</option>{data.services.map(s => <option key={s} value={s}>{label(s)}</option>)}</select></label></div>
        {visible.length === 0 ? <p>No requests match the filters.</p> : <div className="request-table-wrap"><table className="request-table"><thead><tr>{["Request", "Community", "Service", "Capacity", "Priority", "Status", "Created (UTC)", "Actions"].map(h => <th key={h} scope="col">{h}</th>)}</tr></thead><tbody>{visible.map(r => <tr key={r.request_id}><td>{r.request_id}</td><td>{r.community_id} · {communityName(r.community_id)}</td><td>{label(r.service_type)}</td><td>{r.requested_capacity}</td><td>{label(r.priority)}</td><td>{label(r.status)}</td><td>{r.created_at}</td><td>{r.status === "pending" ? <div className="request-actions"><button className="button secondary-button" disabled={saving || !!loadError} onClick={() => edit(r)}>Edit</button><button className="button secondary-button" disabled={saving || !!loadError} onClick={() => cancel(r)}>Cancel</button></div> : "Read only"}</td></tr>)}</tbody></table></div>}
      </section>
    </div>}
  </section>;
}
