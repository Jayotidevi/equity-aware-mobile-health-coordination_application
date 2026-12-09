import Link from "next/link";

export function PlannedPage({ title, description, milestone }: { title: string; description: string; milestone: number }) {
  return <section className="page-content">
    <p className="eyebrow">Planned module · Stage {milestone} milestone</p>
    <h1>{title}</h1>
    <p className="intro">{description}</p>
    <div className="panel">
      <h2>Not yet implemented</h2>
      <p>This module is part of the approved application design. No operations are available here yet.</p>
      <Link className="button" href="/">Return to dashboard</Link>
    </div>
  </section>;
}
