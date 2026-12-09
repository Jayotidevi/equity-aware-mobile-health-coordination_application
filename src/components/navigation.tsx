"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

const groups = [
  { name: "Overview", pages: [["/", "Dashboard"]] },
  { name: "Operations", pages: [["/communities", "Communities"], ["/requests", "Service Requests"], ["/units", "Mobile Units"], ["/matching", "Intelligent Matching"]] },
  { name: "Intelligence", pages: [["/prediction", "Demand Prediction"], ["/equity", "Equity Assessment"], ["/allocation", "Resource Allocation"]] },
  { name: "Coordination", pages: [["/deployment", "Deployment & Scheduling"], ["/crisis", "Crisis Coordination"], ["/oversight", "Human Oversight"]] },
  { name: "Accountability", pages: [["/audit", "Audit & Decision History"]] },
];

export function Navigation() {
  const path = usePathname();
  return <nav className="navigation" aria-label="Application navigation">
    {groups.map(group => <div className="nav-group" key={group.name}>
      <h2>{group.name}</h2>
      {group.pages.map(([href, label]) => <Link key={href} href={href} aria-current={path === href ? "page" : undefined} className={path === href ? "active" : ""}>
        <span>{label}</span>{href !== "/" && href !== "/requests" && href !== "/units" && href !== "/matching" && <span className="planned-label">Planned</span>}
      </Link>)}
    </div>)}
  </nav>;
}
