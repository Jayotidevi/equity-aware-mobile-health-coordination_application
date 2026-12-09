"use client";
import { useEffect, useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import type { Community, MobileUnit, ServiceType, UnitInput, EditableUnitStatus } from "@/lib/models";

type Data = { units: MobileUnit[]; communities: Community[]; services: ServiceType[] };
type Form = Omit<UnitInput, "capacity"> & { capacity: string };
const empty = (): Form => ({ unit_name: "", community_id: "", capabilities: [], capacity: "", status: "available" });
const label = (s: string) => s.replaceAll("_", " ").replace(/^./, c => c.toUpperCase());
const message = (e: unknown) => e instanceof Error ? e.message : "Operation failed";

export default function Page() {
  const [data, setData] = useState<Data | null>(null);
  const [form, setForm] = useState<Form>(empty);
  const [editing, setEditing] = useState<string | null>(null);
  const [revision, setRevision] = useState(0);
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("all");
  const [capability, setCapability] = useState("all");
  useEffect(() => {
    const controller = new AbortController();
    Promise.all([api.units(controller.signal), api.communities(controller.signal), api.serviceCategories(controller.signal)])
      .then(([units, communities, services]) => { if (!controller.signal.aborted) { setData({units, communities, services}); setLoadError(""); } })
      .catch(e => { if (!controller.signal.aborted) setLoadError(message(e)); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [revision]);
  function refresh() { setLoading(true); setLoadError(""); setRevision(n => n+1); }
  function reset() { setEditing(null); setForm(empty()); }
  function edit(unit: MobileUnit) {
    if (unit.status === "deployed") return;
    setEditing(unit.unit_id); setForm({unit_name:unit.unit_name,community_id:unit.community_id,capabilities:unit.capabilities,capacity:String(unit.capacity),status:unit.status}); setError(""); setNotice("");
    document.getElementById("unit-editor")?.scrollIntoView({behavior:"smooth",block:"start"});
  }
  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); if (saving || loading) return;
    setError(""); setNotice("");
    const capacity = Number(form.capacity);
    if (!form.unit_name.trim() || !form.community_id || !form.capabilities.length || !Number.isSafeInteger(capacity) || capacity < 1 || capacity > 2147483647) { setError("Enter a name, location, at least one capability and a positive whole-number capacity."); return; }
    setSaving(true);
    try {
      const payload: UnitInput = {...form, unit_name:form.unit_name.trim(), capacity};
      const saved = editing ? await api.updateUnit(editing, payload) : await api.createUnit(payload);
      setNotice(`${saved.unit_id} ${editing ? "updated" : "created"} successfully.`); reset(); refresh();
    } catch(e) { setError(message(e)); } finally { setSaving(false); }
  }
  const location = (id: string) => data?.communities.find(c => c.community_id === id)?.community_name ?? id;
  const visible = data?.units.filter(u => (status === "all" || u.status === status) && (capability === "all" || u.capabilities.some(c => c === capability)) && `${u.unit_id} ${u.unit_name} ${u.community_id} ${location(u.community_id)}`.toLowerCase().includes(search.trim().toLowerCase())) ?? [];
  const totalAvailable = data?.units.some(u => u.status === "available" && u.available_capacity === null) ? null : data?.units.reduce((sum,u) => sum+(u.available_capacity ?? 0),0);
  const blocked = saving || loading || !!loadError;
  return <section className="page-content">
    <div className="page-heading"><div><p className="eyebrow">Operations · Simulation</p><h1>Mobile Units</h1><p className="intro">Manage simulated unit capabilities, location, availability and daily capacity.</p></div><button className="button" onClick={refresh} disabled={saving || loading}>Refresh data</button></div>
    {loadError && <p className="panel error" role="alert">{loadError} <button className="button" onClick={refresh}>Retry</button></p>}
    {loading && <p className="panel" role="status">Loading unit records…</p>}
    {data && <div className="dashboard">
      <div className="metric-grid"><article className="metric"><h2>Registered units</h2><strong>{data.units.length}</strong></article><article className="metric"><h2>Available units</h2><strong>{data.units.filter(u => u.status === "available").length}</strong></article><article className="metric"><h2>Nominal capacity</h2><strong>{data.units.reduce((n,u) => n+u.capacity,0)}</strong></article><article className="metric"><h2>Available capacity</h2><strong>{totalAvailable === null ? "Unknown" : totalAvailable}</strong></article></div>
      <section className="panel" id="unit-editor"><h2>{editing ? `Edit unit ${editing}` : "Create mobile unit"}</h2><p className="muted">Capacity is managed for the initialized simulation date. Units with coordination history or active reservations cannot be edited here. Deployment status is managed by the future coordination workflow.</p>
        {notice && <p className="request-notice" role="status">{notice}</p>}{error && <p className="request-error" role="alert">{error}</p>}
        <form onSubmit={save}><fieldset disabled={blocked} className="request-fields">
          <label>Unit name<input required maxLength={128} value={form.unit_name} onChange={e=>setForm({...form,unit_name:e.target.value})}/></label>
          <label>Community location<select required value={form.community_id} onChange={e=>setForm({...form,community_id:e.target.value})}><option value="">Select community</option>{data.communities.map(c=><option key={c.community_id} value={c.community_id}>{c.community_id} · {c.community_name}, {c.county}</option>)}</select></label>
          <label>Daily service capacity<input required type="number" min="1" max="2147483647" step="1" value={form.capacity} onChange={e=>setForm({...form,capacity:e.target.value})}/></label>
          <label>Availability status<select value={form.status} onChange={e=>setForm({...form,status:e.target.value as EditableUnitStatus})}>{["available","maintenance","unavailable"].map(s=><option key={s} value={s}>{label(s)}</option>)}</select></label>
          <fieldset><legend>Service capabilities (select at least one)</legend>{data.services.map(s=><label key={s} style={{display:"flex",flexDirection:"row",alignItems:"center",gap:"8px",marginTop:"6px"}}><input type="checkbox" style={{width:"auto",appearance:"auto"}} checked={form.capabilities.includes(s)} onChange={e=>setForm({...form,capabilities:e.target.checked?[...form.capabilities,s]:form.capabilities.filter(c=>c!==s)})}/>{label(s)}</label>)}</fieldset>
          <div className="request-actions"><button className="button" type="submit">{saving?"Saving…":editing?"Save changes":"Create mobile unit"}</button>{editing && <button className="button secondary-button" type="button" onClick={reset}>Discard edits</button>}</div>
        </fieldset></form>
      </section>
      <section className="panel"><h2>Stored mobile units</h2><p className="muted">{visible.length} of {data.units.length} records · Planning date: {data.units[0]?.planning_date ?? "No units recorded"}</p>
        <div className="request-filters"><label>Search ID, name or location<input value={search} onChange={e=>setSearch(e.target.value)}/></label><label>Status<select value={status} onChange={e=>setStatus(e.target.value)}>{["all","available","deployed","maintenance","unavailable"].map(s=><option key={s} value={s}>{label(s)}</option>)}</select></label><label>Capability<select value={capability} onChange={e=>setCapability(e.target.value)}><option value="all">All capabilities</option>{data.services.map(s=><option key={s} value={s}>{label(s)}</option>)}</select></label></div>
        {!visible.length ? <p>No units match the filters.</p> : <div className="request-table-wrap"><table className="request-table"><thead><tr>{["Unit","Location","Capabilities","Status","Nominal","Reserved / consumed","Available","Ledger","Actions"].map(s=><th key={s} scope="col">{s}</th>)}</tr></thead><tbody>{visible.map(u=><tr key={u.unit_id}><td>{u.unit_name}<br/>{u.unit_id}</td><td>{u.community_id} · {location(u.community_id)}</td><td>{u.capabilities.map(label).join(", ") || "None"}</td><td>{label(u.status)}</td><td>{u.capacity}</td><td>{u.capacity_period ? `${u.capacity_period.reserved_capacity} / ${u.capacity_period.consumed_capacity}` : "Unknown"}</td><td>{u.available_capacity ?? "Unknown"}</td><td>{label(u.capacity_state)}</td><td>{u.status === "deployed" || u.capacity_state !== "consistent" || !!u.capacity_period?.reserved_capacity || !!u.capacity_period?.consumed_capacity ? "Read only" : <button className="button secondary-button" disabled={blocked} onClick={()=>edit(u)}>Edit</button>}</td></tr>)}</tbody></table></div>}
      </section>
    </div>}
  </section>;
}
