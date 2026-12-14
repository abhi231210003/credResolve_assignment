import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CredResolve AI Sales Agent — Enterprise FDE Command Center",
  description: "End-to-End AI Sales Agent, Autonomous Follow-up Orchestrator, and Automated BI Platform for CredResolve",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
