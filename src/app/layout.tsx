import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Navigation } from "@/components/navigation";
import "./globals.css";

export const metadata: Metadata = {
  title: "Mobile Health Coordination",
  description: "Equity-aware mobile health and crisis care coordination research simulation",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="en"><body>
    <a className="skip-link" href="#main-content">Skip to content</a>
    <header className="app-header">
      <div className="brand"><span className="brand-mark" aria-hidden="true">+</span><div><p>Mobile Health Coordination</p><small>Equity-aware intelligent coordination</small></div></div>
      <span className="simulation-tag">Simulation mode</span>
    </header>
    <div className="app-shell">
      <aside className="sidebar"><Navigation /></aside>
      <main id="main-content">{children}</main>
    </div>
    <footer>Research prototype · No clinical decisions or live dispatch</footer>
  </body></html>;
}
