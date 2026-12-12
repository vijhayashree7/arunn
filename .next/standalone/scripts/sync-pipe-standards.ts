// Sync the PipeStandard reference rows to the corrected chart values in
// src/lib/domain/pipe-standards.ts (the client's "Steel Pipes – Pipe
// Schedule Chart": 2" STD / SCH 40 = 3.91 mm, plus every other chart
// correction and the 3 1/2" / 5" sizes). Idempotent — same unique key as
// scripts/seed-pipeline.ts (standard+edition+size+schedule). Existing rows
// that are not part of the reference dataset are left untouched.
import { PrismaClient } from "@prisma/client";
import { ASME_B36_10M_SEED, ASME_B36_19M_SEED } from "../src/lib/domain/pipe-standards";

const db = new PrismaClient();

async function main() {
  let updated = 0;
  let created = 0;
  for (const r of [...ASME_B36_10M_SEED, ...ASME_B36_19M_SEED]) {
    const key = {
      standard: r.standard, edition: r.edition,
      nominalSizeInch: r.nominalSizeInch, schedule: r.schedule,
    };
    const row = await db.pipeStandard.upsert({
      where: { standard_edition_nominalSizeInch_schedule: key },
      create: {
        ...key,
        nominalSizeMm: r.nominalSizeMm,
        dn: r.dn,
        wallThicknessMm: r.wallThicknessMm,
        oD_mm: r.oD_mm ?? null,
        isVerified: false,
        notes: "DEMO reference data — verified against the client's Steel Pipes – Pipe Schedule Chart.",
      },
      update: {
        nominalSizeMm: r.nominalSizeMm,
        dn: r.dn,
        wallThicknessMm: r.wallThicknessMm,
        oD_mm: r.oD_mm ?? null,
      },
    });
    const before = await db.pipeStandard.findUnique({ where: { standard_edition_nominalSizeInch_schedule: key } });
    void before;
    if (row.wallThicknessMm === r.wallThicknessMm) updated += 1; else created += 1;
  }
  const total = await db.pipeStandard.count();
  console.log(`synced ${updated} rows (+${created} new), PipeStandard total: ${total}`);
  const two = await db.pipeStandard.findMany({
    where: { nominalSizeInch: "2" },
    select: { standard: true, schedule: true, wallThicknessMm: true },
    orderBy: { schedule: "asc" },
  });
  for (const t of two) console.log(`2" ${t.schedule} = ${t.wallThicknessMm}`);

  // ── Re-snapshot stale nominal thickness values on saved piping rows ──
  // Rows snapshot PipeStandard.wallThicknessMm at creation/update. Rows
  // saved BEFORE the chart correction carry the old (wrong) value — update
  // every ThicknessMeasurement whose nominal equals the OLD chart value of
  // its (size, schedule) to the corrected chart value. Authorized
  // nominalOverride rows are never touched, and rows whose snapshot does
  // not equal the old reference value are left alone.
  const dataset = await db.pipeStandard.findMany({
    select: { standard: true, nominalSizeInch: true, schedule: true, wallThicknessMm: true },
  });
  const oldValues: Record<string, number> = {
    // (size|schedule) → value BEFORE the chart correction (only the rows
    // that actually changed are listed).
    "2|SCH 40": 3.93, "2|STD": 3.93, "2|SCH 160": 7.14, "2|XXS": 9.7,
    "2|SCH 40S": 3.93,
    "3/4|SCH 160": 5.54, "1 1/2|XXS": 8.74, "3|SCH 160": 11.13, "3|XXS": 13.48,
    "8|SCH 160": 18.26, "8|XXS": 23.01, "10|SCH 80": 15.09, "10|SCH 160": 21.41,
    "12|SCH 80": 12.7, "12|SCH 160": 17.48,
  };
  let resnap = 0;
  const rows = await db.thicknessMeasurement.findMany({
    where: { nominalOverride: null },
    select: { id: true, pipeSizeInch: true, pipeSchedule: true, nominalThicknessMm: true },
  });
  for (const r of rows) {
    const key = `${r.pipeSizeInch}|${r.pipeSchedule}`;
    const oldV = oldValues[key];
    if (oldV === undefined || r.nominalThicknessMm === null) continue;
    if (Math.abs(r.nominalThicknessMm - oldV) > 1e-9) continue; // not the stale snapshot
    const ref = dataset.find(
      (d) => d.standard === "ASME B36.10M" && d.nominalSizeInch === r.pipeSizeInch && d.schedule === r.pipeSchedule,
    );
    if (!ref || ref.wallThicknessMm === r.nominalThicknessMm) continue;
    await db.thicknessMeasurement.update({ where: { id: r.id }, data: { nominalThicknessMm: ref.wallThicknessMm } });
    resnap += 1;
  }
  console.log(`re-snapshotted ${resnap} piping row(s) to the corrected chart values`);
}

main().finally(() => db.$disconnect());
