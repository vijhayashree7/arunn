#!/usr/bin/env python3
"""Metro preview mirrors the new PDF: Approvals footer + 10 pt table text.

The Metro review/detail preview is an HTML mirror of the generated PDF
(same values, same hidden columns). This script:
  1. replaces the old SignPreview (Name/Signature/Date, two columns) with
     ApprovalsPreview — the reference footer layout: Approvals |
     Inspected & Reviewed By | Approved By, with Organization / Name /
     Signature / Date rows and a tall signature row — used by ALL FOUR
     type previews;
  2. formats the footer dates dd-MMM-yyyy exactly like the PDF's
     fmtDateHuman;
  3. bumps the preview table text from 11px to 13px (≈10 pt, the new PDF
     table size) on the shared table primitives.
"""
P = "src/components/views/metro-report-detail-view.tsx"
src = open(P).read()


def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:80]!r}"
    src = src.replace(old, new)


# ── 1. ApprovalsPreview replaces SignPreview ──
rep('''function SignPreview(o: {
  leftHeading: string; rightHeading: string;
  leftName: string; leftDate: string; rightName: string; rightDate: string;
}) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[520px] border-collapse text-[11px]">
        <thead>
          <tr className="bg-zinc-50">
            <th className="w-24 border px-2 py-1" />
            <th className="border px-2 py-1 font-semibold">{o.leftHeading}</th>
            <th className="border px-2 py-1 font-semibold">{o.rightHeading}</th>
          </tr>
        </thead>
        <tbody>
          <tr><td className="border px-2 py-1.5 font-semibold">Name</td><td className="border px-2 py-1.5">{o.leftName || ""}</td><td className="border px-2 py-1.5">{o.rightName || ""}</td></tr>
          <tr><td className="border px-2 py-1.5 font-semibold">Signature</td><td className="border px-2 py-1.5" /><td className="border px-2 py-1.5" /></tr>
          <tr><td className="border px-2 py-1.5 font-semibold">Date</td><td className="border px-2 py-1.5">{o.leftDate || ""}</td><td className="border px-2 py-1.5">{o.rightDate || ""}</td></tr>
        </tbody>
      </table>
    </div>
  );
}''',
    '''function fmtHuman(v: string): string {
  if (!v) return "";
  const d = new Date(v);
  if (isNaN(d.getTime())) return v;
  return `${String(d.getDate()).padStart(2, "0")}-` +
    `${d.toLocaleString("en-GB", { month: "short" })}-${d.getFullYear()}`;
}

/** Approvals footer preview — mirrors drawApprovalsFooter in the PDF
 *  generator (reference layout: Approvals | Inspected & Reviewed By |
 *  Approved By, with Organization / Name / Signature / Date rows). */
function ApprovalsPreview(o: {
  inspectedOrg: string; approvedOrg: string;
  inspectedName: string; approvedName: string;
  inspectedDate: string; approvedDate: string;
}) {
  const rows: Array<[string, string, string]> = [
    ["Organization", o.inspectedOrg, o.approvedOrg],
    ["Name", o.inspectedName, o.approvedName],
    ["Signature", "", ""],
    ["Date", fmtHuman(o.inspectedDate), fmtHuman(o.approvedDate)],
  ];
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[560px] border-collapse text-[13px]">
        <thead>
          <tr className="bg-zinc-50">
            <th className="w-24 border px-2 py-1 font-semibold">Approvals</th>
            <th className="border px-2 py-1 font-semibold">Inspected &amp; Reviewed By</th>
            <th className="border px-2 py-1 font-semibold">Approved By</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(([k, a, b]) => (
            <tr key={k}>
              <td className="border px-2 py-1.5 font-semibold">{k}</td>
              <td className={`border px-2 py-1.5 ${k === "Signature" ? "h-14" : ""}`}>{a}</td>
              <td className={`border px-2 py-1.5 ${k === "Signature" ? "h-14" : ""}`}>{b}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}''')

# ── 2. MPT call site ──
rep('''      <SignPreview
        leftHeading="Inspected by Arun Tech"
        rightHeading={S(signOff, "approvedByHeading") || `Reviewed by ${clientName}`}
        leftName={S(signOff, "inspectedName")}
        leftDate={S(signOff, "inspectedDate")}
        rightName={S(signOff, "approvedName")}
        rightDate={S(signOff, "approvedDate")}
      />''',
    '''      <ApprovalsPreview
        inspectedOrg="Arun Tech Industrial Services Pvt Ltd"
        approvedOrg={clientName}
        inspectedName={S(signOff, "inspectedName")}
        approvedName={S(signOff, "approvedName")}
        inspectedDate={S(signOff, "inspectedDate")}
        approvedDate={S(signOff, "approvedDate")}
      />''')

# ── 3. DPT call site ──
rep('''      <SignPreview
        leftHeading={S(state, "inspectedByHeading") || "Inspected & Reviewed by Arun Tech Industrial Services Pvt Ltd"}
        rightHeading={S(state, "approvedByHeading") || `Approved by ${clientName}`}
        leftName={S(state, "inspectedName")}
        leftDate={S(state, "approvalDate")}
        rightName={S(state, "approvedName")}
        rightDate={S(state, "approvalDate")}
      />''',
    '''      <ApprovalsPreview
        inspectedOrg="Arun Tech Industrial Services Pvt Ltd"
        approvedOrg={clientName}
        inspectedName={S(state, "inspectedName")}
        approvedName={S(state, "approvedName")}
        inspectedDate={S(state, "approvalDate")}
        approvedDate={S(state, "approvalDate")}
      />''')

# ── 4. UT call site (InfoRow → ApprovalsPreview) ──
rep('''      <InfoRow cols={3} items={[
        ["Inspected by", "ARUNTECH INDUSTRIAL SERVICES PRIVATE LIMITED"],
        ["Name", S(state, "inspectedName")],
        ["Date", S(state, "inspectedDate")],
      ]} />''',
    '''      <ApprovalsPreview
        inspectedOrg="Arun Tech Industrial Services Pvt Ltd"
        approvedOrg={((report.client as { name?: string } | null)?.name ?? "")}
        inspectedName={S(state, "inspectedName")}
        approvedName=""
        inspectedDate={S(state, "inspectedDate")}
        approvedDate=""
      />''')

# ── 5. WPQT call site (InfoRow → ApprovalsPreview) ──
rep('''      <InfoRow cols={3} items={[
        ["Accepted by — Date", S(state, "acceptedDate")],
        ["Accepted by — Name", S(state, "acceptedName")],
      ]} />''',
    '''      <ApprovalsPreview
        inspectedOrg="Arun Tech Industrial Services Pvt Ltd"
        approvedOrg={((report.client as { name?: string } | null)?.name ?? "")}
        inspectedName={((report.inspector as { name?: string } | null)?.name ?? "")}
        approvedName={S(state, "acceptedName")}
        inspectedDate=""
        approvedDate={S(state, "acceptedDate")}
      />''')

# ── 6. preview table text ≈10 pt (13px) ──
rep('function InfoRow({ items, cols = 3 }: { items: Array<[string, string]>; cols?: number }) {',
    'function InfoRow({ items, cols = 3 }: { items: Array<[string, string]>; cols?: number }) {')
rep('className="w-44 shrink-0 border-r bg-zinc-50 px-2 py-1.5 text-[11px] font-semibold text-zinc-700"',
    'className="w-44 shrink-0 border-r bg-zinc-50 px-2 py-1.5 text-[13px] font-semibold text-zinc-700"')
rep('<table className="w-full min-w-[640px] border-collapse text-[11px]">',
    '<table className="w-full min-w-[640px] border-collapse text-[13px]">')
rep('<div key={k} className="rounded border px-2 py-1 text-[11px]"><span className="font-semibold">{k}:</span> {String(v)}</div>',
    '<div key={k} className="rounded border px-2 py-1 text-[13px]"><span className="font-semibold">{k}:</span> {String(v)}</div>',
    count=2)
rep('<div className="w-52 shrink-0 border-r px-2 py-1.5 text-[11px] font-semibold text-zinc-700">{k}</div>',
    '<div className="w-52 shrink-0 border-r px-2 py-1.5 text-[13px] font-semibold text-zinc-700">{k}</div>')

open(P, "w").write(src)
print("metro detail preview updated")
print("SignPreview refs left:", src.count("SignPreview"))
print("ApprovalsPreview refs:", src.count("ApprovalsPreview"))
