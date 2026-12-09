import type { Community, MobileUnit, ServiceRequest, ServiceType, Summary, RequestInput, RequestUpdate, UnitInput, UnitUpdate, MatchInput, MatchResult } from "./models";

export class ApiError extends Error {
  constructor(public readonly status: number, message: string) { super(message); this.name = "ApiError"; }
}

/** Same-origin API access through the existing Next.js proxy. */
export async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(path, { cache: "no-store", signal, headers: { Accept: "application/json" } });
  if (!response.ok) {
    const body: unknown = await response.json().catch(() => null);
    const detail = body && typeof body === "object" && "detail" in body && typeof body.detail === "string" ? body.detail : `Request failed (${response.status})`;
    throw new ApiError(response.status, detail);
  }
  return await response.json() as T;
}

async function writeJson<T>(path: string, method: "POST" | "PATCH", data: unknown): Promise<T> {
  const response = await fetch(path, { method, cache: "no-store", headers: { Accept: "application/json", "Content-Type": "application/json" }, body: JSON.stringify(data) });
  if (!response.ok) {
    const body: unknown = await response.json().catch(() => null);
    const detail = body && typeof body === "object" && "detail" in body ? body.detail : null;
    const errors = Array.isArray(detail) ? detail.map(item => typeof item?.msg === "string" ? item.msg : "Invalid field").join("; ") : null;
    throw new ApiError(response.status, typeof detail === "string" ? detail : errors || `Request failed (${response.status})`);
  }
  return await response.json() as T;
}

export const api = {
  match: (data: MatchInput) => writeJson<MatchResult>("/api/matching", "POST", data),
  createUnit: (data: UnitInput) => writeJson<MobileUnit>("/api/units", "POST", data),
  updateUnit: (id: string, data: UnitUpdate) => writeJson<MobileUnit>(`/api/units/${encodeURIComponent(id)}`, "PATCH", data),
  createRequest: (data: RequestInput) => writeJson<ServiceRequest>("/api/requests", "POST", data),
  updateRequest: (id: string, data: RequestUpdate) => writeJson<ServiceRequest>(`/api/requests/${encodeURIComponent(id)}`, "PATCH", data),
  dashboard: (signal?: AbortSignal) => getJson<Summary>("/api/dashboard", signal),
  communities: (signal?: AbortSignal) => getJson<Community[]>("/api/communities", signal),
  community: (id: string, signal?: AbortSignal) => getJson<Community>(`/api/communities/${encodeURIComponent(id)}`, signal),
  serviceCategories: (signal?: AbortSignal) => getJson<ServiceType[]>("/api/service-categories", signal),
  requests: (signal?: AbortSignal) => getJson<ServiceRequest[]>("/api/requests", signal),
  request: (id: string, signal?: AbortSignal) => getJson<ServiceRequest>(`/api/requests/${encodeURIComponent(id)}`, signal),
  units: (signal?: AbortSignal) => getJson<MobileUnit[]>("/api/units", signal),
  unit: (id: string, signal?: AbortSignal) => getJson<MobileUnit>(`/api/units/${encodeURIComponent(id)}`, signal),
};
