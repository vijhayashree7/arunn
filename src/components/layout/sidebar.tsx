"use client";

import {
  Building2,
  ScrollText,
  ShieldCheck,
  LogOut,
  HardHat,
  History,
  Users,
  KeyRound,
  FilePlus2,
  ChevronDown,
  ChevronRight,
} from "lucide-react";
import { useEffect, useState } from "react";
import { useAppStore, type ViewKey } from "@/lib/store";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

// All sidebar items. Each item declares which dashboard roles can see it.
// ADMIN sees everything; EMPLOYEE sees only their own dashboard and reports.
//
// NOTE: Equipment Master (and its CSV Import/Export + equipment Inspections
// views) was intentionally REMOVED from this application. Do NOT re-add
// those navigation items. The navigation contains only report-workflow
// sections with clear, non-duplicated purposes:
//   • Report History  — previously created / submitted / approved reports
//   • Employees, Clients & Plants, Audit Log — admin tools
//
// NOTE: The Pipe Standards management page was removed from the Admin Site
// (no sidebar item, no view). The PipeStandard database table, its seeded
// reference data and the /api/pipe-standards endpoints are PRESERVED — the
// piping report workflow still reads nominal wall thickness values from
// them. Do not re-add the admin navigation item.
const NAV: Array<{
  key: ViewKey;
  label: string;
  icon: React.ElementType;
  roles: Array<"ADMIN" | "EMPLOYEE">;
}> = [
  // Admin's own dashboard
  { key: "admin-dashboard", label: "Admin Dashboard", icon: ShieldCheck, roles: ["ADMIN"] },
  // Employee's own dashboard
  { key: "employee-dashboard", label: "My Dashboard", icon: HardHat, roles: ["EMPLOYEE"] },
  // Report History (Piping + Vessel reports; draft → review → approved).
  // Single report section — there is deliberately no duplicate report nav item.
  { key: "pipeline-reports", label: "Report History", icon: History, roles: ["ADMIN", "EMPLOYEE"] },
  // New Inspection Report (permanent third nav item, client request):
  // opens the equipment / report-type selection screen for creating a new
  // report. Available to both roles immediately after login.
  { key: "pipeline-report-type-selector", label: "New Inspection Report", icon: FilePlus2, roles: ["ADMIN", "EMPLOYEE"] },
  // Admin-only views
  { key: "employees", label: "Employees", icon: Users, roles: ["ADMIN"] },
  { key: "clients", label: "Clients & Plants", icon: Building2, roles: ["ADMIN"] },
  { key: "audit-logs", label: "Audit Log", icon: ScrollText, roles: ["ADMIN"] },
];

// Expandable categories under the "New Inspection Report" sidebar item —
// the same categories as the selector's top dropdown. Selecting one
// navigates to that category's report selection page directly.
const NEW_REPORT_CATEGORIES: Array<{
  key: "PIPING" | "VESSEL" | "TANK" | "METRO" | "VBT" | "ECT" | "RFET" | "HARDNESS" | "UTGOV" | "RLE";
  label: string;
}> = [
  { key: "PIPING", label: "Piping" },
  { key: "VESSEL", label: "Vessel" },
  { key: "TANK", label: "Tank" },
  { key: "METRO", label: "Metro" },
  { key: "VBT", label: "VBT" },
  { key: "ECT", label: "ECT" },
  { key: "RFET", label: "RFET" },
  { key: "HARDNESS", label: "Hardness Testing" },
  { key: "UTGOV", label: "UT (GOV)" },
  { key: "RLE", label: "RLA" },
];

export function AppSidebar() {
  const { view, setView, user, setUser, goToMyDashboard, openNewInspectionCategory, pendingSelectorEquipment } = useAppStore();
  // ── Active report mapping (client request): the currently opened report
  //    module is highlighted in the sidebar. Dedicated modules map their
  //    own editor/detail views; the shared pipeline modules (Piping,
  //    Vessel, Tank, Metro, RLA) highlight while their category is selected
  //    on the report-type selector screen.
  const ACTIVE_CATEGORY_VIEWS: Partial<Record<(typeof NEW_REPORT_CATEGORIES)[number]["key"], string[]>> = {
    VBT: ["vbt-report-form", "vbt-report-detail"],
    ECT: ["ect-report-form", "ect-report-detail"],
    RFET: ["rfet-report-form", "rfet-report-detail"],
    HARDNESS: ["hardness-report-form", "hardness-report-detail"],
    UTGOV: ["ut-gov-report-form", "ut-gov-report-detail"],
    RLE: ["rla-report-form", "rla-report-detail"],
  };
  const categoryActive = (key: (typeof NEW_REPORT_CATEGORIES)[number]["key"]): boolean =>
    (view === "pipeline-report-type-selector" && pendingSelectorEquipment === key) ||
    (ACTIVE_CATEGORY_VIEWS[key] ?? []).includes(view);
  // "New Inspection Report" expandable category menu (client request):
  // the main item still opens the selection screen; the chevron toggles
  // the category submenu. It auto-expands while the selection screen is
  // open so the active location stays visible.
  const [newReportExpanded, setNewReportExpanded] = useState(false);
  useEffect(() => {
    if (view === "pipeline-report-type-selector") setNewReportExpanded(true);
  }, [view]);

  // ── Set Password (Google-only accounts) ──
  // Shown when the signed-in account has no password yet (registered
  // via Google, passwordSet=false). After setting one, both Google
  // sign-in and email/password sign-in work for the account.
  const [pwOpen, setPwOpen] = useState(false);
  const [pw, setPw] = useState("");
  const [pw2, setPw2] = useState("");
  const [pwError, setPwError] = useState<string | null>(null);
  const [pwBusy, setPwBusy] = useState(false);

  async function submitPassword(e: React.FormEvent) {
    e.preventDefault();
    setPwError(null);
    if (pw.length < 8) {
      setPwError("Password must be at least 8 characters long.");
      return;
    }
    if (pw !== pw2) {
      setPwError("The two passwords do not match.");
      return;
    }
    setPwBusy(true);
    try {
      const res = await fetch("/api/auth/set-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ newPassword: pw }),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(body?.error ?? "Could not set the password.");
      }
      setUser({ ...user!, passwordSet: true });
      setPwOpen(false);
      setPw("");
      setPw2("");
    } catch (err) {
      setPwError(err instanceof Error ? err.message : "Could not set the password.");
    } finally {
      setPwBusy(false);
    }
  }
  if (!user) return null;
  const visibleNav = NAV.filter((n) => n.roles.includes(user.dashboardRole));

  return (
    <aside className="flex h-screen w-64 shrink-0 flex-col bg-sidebar text-sidebar-foreground border-r border-sidebar-border">
      {/* Brand — official ArunTech logo (exact image, aspect preserved) */}
      <div className="flex items-center gap-3 px-5 py-5 border-b border-sidebar-border">
        <button
          onClick={goToMyDashboard}
          className="flex h-12 w-12 shrink-0 items-center justify-center rounded-md bg-white/95 hover:opacity-90 transition-opacity"
          title="Back to dashboard"
        >
          <img
            src="/aruntech-logo.png"
            alt="ArunTech logo"
            width={170}
            height={222}
            className="h-10 w-auto object-contain"
          />
        </button>
        <div className="flex flex-col">
          <span className="text-sm font-bold tracking-tight leading-tight">
            ArunTech
          </span>
          <span className="text-xs text-sidebar-foreground/70 leading-tight">
            Inspection Report Automation
          </span>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 overflow-y-auto px-3 py-4">
        <ul className="space-y-1">
          {visibleNav.map((item) => {
            const Icon = item.icon;
            const active = view === item.key;
            const isNewReport = item.key === "pipeline-report-type-selector";
            return (
              <li key={item.key}>
                <div className={cn(isNewReport && "flex items-center gap-1")}>
                  <button
                    onClick={() => setView(item.key)}
                    className={cn(
                      "relative flex w-full items-center gap-3 rounded-md px-3 py-2.5 text-[15px] font-semibold transition-colors",
                      isNewReport && "flex-1",
                      active
                        ? "bg-sidebar-accent text-sidebar-accent-foreground"
                        : "text-sidebar-foreground/80 hover:bg-sidebar-accent/70 hover:text-sidebar-accent-foreground",
                    )}
                  >
                    {active && (
                      <span aria-hidden className="absolute left-0 top-1/2 h-6 w-1 -translate-y-1/2 rounded-r-full bg-sidebar-primary" />
                    )}
                    <Icon className="h-[18px] w-[18px] shrink-0" />
                    <span>{item.label}</span>
                  </button>
                  {isNewReport && (
                    <button
                      type="button"
                      aria-label={newReportExpanded ? "Collapse report categories" : "Expand report categories"}
                      aria-expanded={newReportExpanded}
                      onClick={() => setNewReportExpanded((v) => !v)}
                      className="rounded-md p-2 text-sidebar-foreground/70 transition-colors hover:bg-sidebar-accent/70 hover:text-sidebar-accent-foreground shrink-0"
                    >
                      {newReportExpanded ? <ChevronDown className="h-[18px] w-[18px]" /> : <ChevronRight className="h-[18px] w-[18px]" />}
                    </button>
                  )}
                </div>
                {isNewReport && newReportExpanded && (
                  <ul className="mt-1.5 space-y-1 pl-6">
                    {NEW_REPORT_CATEGORIES.map((cat) => {
                      const catActiveNow = categoryActive(cat.key);
                      return (
                        <li key={cat.key}>
                          <button
                            onClick={() => openNewInspectionCategory(cat.key)}
                            className={cn(
                              "relative flex w-full items-center gap-2.5 rounded-md px-3 py-2 text-[13px] font-medium transition-colors",
                              catActiveNow
                                ? "bg-sidebar-accent font-semibold text-sidebar-accent-foreground"
                                : "text-sidebar-foreground/75 hover:bg-sidebar-accent/70 hover:text-sidebar-accent-foreground",
                            )}
                          >
                            {catActiveNow && (
                              <span aria-hidden className="absolute left-0 top-1/2 h-4 w-1 -translate-y-1/2 rounded-r-full bg-sidebar-primary" />
                            )}
                            {/* alignment dot — keeps every report name aligned
                                with its row regardless of label length; the
                                RFET entry additionally carries a "new" tint */}
                            <span aria-hidden className={cn("h-1.5 w-1.5 shrink-0 rounded-full", catActiveNow ? "bg-sidebar-primary" : "bg-sidebar-foreground/40")} />
                            <span className="truncate">{cat.label}</span>
                          </button>
                        </li>
                      );
                    })}
                  </ul>
                )}
              </li>
            );
          })}
        </ul>
      </nav>

      {/* User footer */}
      <div className="border-t border-sidebar-border p-4">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-full bg-sidebar-accent text-sidebar-accent-foreground text-sm font-bold uppercase">
            {user.name.charAt(0)}
          </div>
          <div className="min-w-0 flex-1">
            <div className="truncate text-sm font-semibold text-sidebar-foreground">
              {user.name}
            </div>
            <div className="flex items-center gap-2">
              <Badge
                variant="outline"
                className="h-5 px-1.5 text-[10px] uppercase border-sidebar-primary/50 text-sidebar-primary"
              >
                {user.dashboardRole === "ADMIN" ? "Administrator" : "Employee"}
              </Badge>
            </div>
          </div>
        </div>
        {user.passwordSet === false && (
          <Button
            variant="ghost"
            size="sm"
            className="mt-3 w-full justify-start text-sidebar-foreground/80 hover:bg-sidebar-accent/60 hover:text-sidebar-accent-foreground"
            onClick={() => {
              setPwError(null);
              setPw("");
              setPw2("");
              setPwOpen(true);
            }}
          >
            <KeyRound className="mr-2 h-4 w-4" />
            Set Password
          </Button>
        )}
        <Dialog open={pwOpen} onOpenChange={setPwOpen}>
          <DialogContent className="sm:max-w-sm">
            <DialogHeader>
              <DialogTitle>Set a password</DialogTitle>
              <DialogDescription>
                Your account was registered through Google and doesn&apos;t have
                a password yet. Create one to also sign in with your email
                address and password. It must be at least 8 characters.
              </DialogDescription>
            </DialogHeader>
            <form onSubmit={submitPassword} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="setpw-new">New password</Label>
                <Input
                  id="setpw-new"
                  type="password"
                  autoComplete="new-password"
                  value={pw}
                  onChange={(e) => setPw(e.target.value)}
                  minLength={8}
                  required
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="setpw-confirm">Confirm password</Label>
                <Input
                  id="setpw-confirm"
                  type="password"
                  autoComplete="new-password"
                  value={pw2}
                  onChange={(e) => setPw2(e.target.value)}
                  minLength={8}
                  required
                />
              </div>
              {pwError && (
                <p className="text-sm text-red-600" role="alert">
                  {pwError}
                </p>
              )}
              <DialogFooter>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setPwOpen(false)}
                  disabled={pwBusy}
                >
                  Cancel
                </Button>
                <Button type="submit" disabled={pwBusy}>
                  {pwBusy ? "Saving…" : "Set password"}
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
        <Button
          variant="ghost"
          size="sm"
          className="mt-3 w-full justify-start text-sidebar-foreground/80 hover:bg-sidebar-accent/60 hover:text-sidebar-accent-foreground"
          onClick={async () => {
            // Clear the localStorage token (client-side) + DELETE cookie (server-side)
            try {
              if (typeof window !== "undefined") {
                window.localStorage.removeItem("ira_session_token");
              }
            } catch { /* ignore */ }
            try {
              await fetch("/api/auth", { method: "DELETE", credentials: "include" });
            } catch { /* ignore */ }
            setUser(null);
            setView("dashboard");
          }}
        >
          <LogOut className="mr-2 h-4 w-4" />
          Sign out
        </Button>
        <div className="mt-3 flex items-center gap-1.5 px-1 text-[10px] text-sidebar-foreground/60">
          <ShieldCheck className="h-3 w-3" />
          <span>DEMO BUILD · Use for evaluation only</span>
        </div>
      </div>
    </aside>
  );
}

// (no legacy LayoutDashboard export — removed with the Equipment Master era)
