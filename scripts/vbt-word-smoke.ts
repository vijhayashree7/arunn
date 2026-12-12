// Smoke test for generateVbtReportWord — seeds a TEMP sqlite DB, generates
// the .docx and writes it next to this script. Never part of the app.
import { PrismaClient } from "@prisma/client";
import { writeFileSync } from "fs";
import { join } from "path";
import { generateVbtReportWord } from "@/lib/word/vbt-report";

const FX = "/home/z/my-project/scripts/tmp-vbt-smoke/fixtures";
const OUT = "/home/z/my-project/scripts/tmp-vbt-smoke/out.docx";

const RT1_OBSERVATIONS = "RT1:" + JSON.stringify({
  segs: [
    { t: "Observation summary for the vacuum box test:", b: true },
    { t: "\n" },
    { t: "Weld seams W-12 and W-15 showed stable foam with no bubble " },
    { t: "formation at the applied vacuum of 21 in.Hg.", i: true },
    { t: "\n" },
    { t: "One patch of porosity", b: true },
    { t: " was observed at sketch plate S-44; re-tested after grinding — accepted." },
  ],
});

async function main(): Promise<void> {
  const db = new PrismaClient({ log: [] });
  const inspector = await db.user.create({
    data: { email: "vbt-smoke@example.test", name: "Smoke Inspector", passwordHash: "x", role: "INSPECTOR" },
  });
  const client = await db.client.create({
    data: {
      name: "Smoke Client Industries",
      contactName: "R. Kumar",
      contactPhone: "+91 90000 00000",
      contactEmail: "rk@example.test",
      address: "Plot 14, Industrial Estate, Vizag",
    },
  });
  const plant = await db.plant.create({ data: { clientId: client.id, name: "Vizag Terminal", location: "Vizag" } });

  const state = {
    tankName: "Test Storage Tank T-101",
    tankNo: "TANK-101",
    unit: "Unit 200 – Tank Farm",
    signPrepared: { name: "K. Ravi", designation: "NDT Level II", date: "2026-12-01" },
    signReviewed: { name: "", designation: "", date: "2026-12-02" },
    signApproved: { name: "", designation: "", date: "" },
    results: "The vacuum box test was completed on all bottom plate welds.\nNo leak paths were detected and the tank base is fit for service.\nThe corner welds were tested with the corner box at the same vacuum.",
    observations: RT1_OBSERVATIONS,
    jointWeldRows: [
      { id: "r1", location: "Sketch Plates", joint: "Butt Joint", weld: "Butt Weld" },
      { id: "r2", location: "Sketch Plates", joint: "Lap Joint", weld: "Fillet Weld" },
      { id: "r3", location: "Annular Plates", joint: "Butt Joint", weld: "Butt Weld" },
    ],
    typeOfVacuumBoxUsed: "Flat Type + Corner Type",
    testPressure: "-0.5 kg/cm2",
    testMedium: "Soap Solution",
    testSurfaceTemperature: "30",
    durationOfTest: "15",
    vacuumBoxFlatSerial: "VB-FLAT-01",
    vacuumBoxFlatCalDue: "2026-06-30",
    vacuumBoxCornerSerial: "VB-CORNER-02",
    vacuumBoxCornerCalDue: "2026-08-15",
    pressureGaugeSerialNo: "PG-221",
    pressureGaugeCalDue: "2026-09-15",
    acceptanceCriteria: "No Bubbles accepted",
    technical: {
      item: "", tankNo: "TANK-101", tankDescription: "Cylindrical storage tank",
      tankDiameter: "12", tankHeight: "14", capacity: "1500",
      material: "IS 2062 GR.B", bottomPlateThickness: "8",
      noOfAnnularPlates: "42", noOfSketchPlates: "118",
      noOfWeldsForFlatTest: "96", totalLengthOfWeldsFlat: "412",
      totalLengthOfWeldsCorner: "148", typeOfConstruction: "Above Ground Vertical Type",
    },
    standards: [
      { id: "s1", code: "ASME V", description: "Non-Destructive Examination" },
      { id: "s2", code: "API Std. 650", description: "Welded Steel Tanks for Oil Storage" },
      { id: "s3", code: "QF 71085", description: "Leak Test report\nManufacturer's Operations Manual" },
    ],
    activities: [{ id: "a1", label: "Visual Inspection" }, { id: "a2", label: "Vacuum Box Test" }],
    standardsTouched: true,
    activitiesTouched: true,
  };

  const photo = (fileName: string, filePath: string, mimeType: string, category: string, sortOrder: number, caption?: string) => ({
    fileName, filePath, fileSize: 1234, mimeType, category, sortOrder, caption: caption ?? null,
  });

  const report = await db.vbtInspection.create({
    data: {
      reportNumber: "ATL/VBT/SMOKE/DEC-2026/01",
      reportType: "VBT",
      clientId: client.id,
      plantId: plant.id,
      location: "Vizag Terminal",
      inspectionDate: new Date("2026-12-05"),
      status: "Approved",
      inspectorId: inspector.id,
      inspectorName: "K. Ravi",
      formState: JSON.stringify(state),
      approvedAt: new Date("2026-12-10"),
      approvedByName: "Admin",
      photos: {
        create: [
          photo("primary.png", join(FX, "primary.png"), "image/png", "PRIMARY", 0, "Tank bottom before testing"),
          photo("insp1.png", join(FX, "insp1.png"), "image/png", "INSPECTION", 0, "Weld W-10 foam check"),
          photo("insp2.png", join(FX, "insp2.png"), "image/png", "INSPECTION", 1, ""),
          photo("insp3.png", join(FX, "insp3.png"), "image/png", "INSPECTION", 2, "Corner joint C-2"),
          photo("insp4.png", join(FX, "insp4.png"), "image/png", "INSPECTION", 3, ""),
          photo("insp5.png", join(FX, "insp5.png"), "image/png", "INSPECTION", 4, "Annular seam A-7"),
          photo("insp6.png", join(FX, "insp6.png"), "image/png", "INSPECTION", 5, ""),
          photo("insp7.png", join(FX, "insp7.png"), "image/png", "INSPECTION", 6, "Sketch plate S-44"),
          photo("drawing1.png", join(FX, "drawing1.png"), "image/png", "DRAWING", 0, "Bottom plate layout"),
          photo("drawing2.pdf", join(FX, "drawing2.pdf"), "application/pdf", "DRAWING", 1, "Annular plate layout"),
          photo("cert_cal1.png", join(FX, "cert_cal1.png"), "image/png", "CERT_CALIBRATION", 0, "Vacuum box gauge cert"),
          photo("cert_cal2.png", join(FX, "cert_cal2.png"), "image/png", "CERT_CALIBRATION", 1, ""),
          photo("cert_ins1.png", join(FX, "cert_ins1.png"), "image/png", "CERT_INSPECTION", 0, "Inspector Level II cert"),
          photo("cert_eq1.png", join(FX, "cert_eq1.png"), "image/png", "CERT_EQUIPMENT", 0, ""),
          photo("sign.png", join(FX, "sign.png"), "image/png", "SIGN_PREPARED", 0, ""),
        ],
      },
    },
  });

  const t0 = Date.now();
  const buf = await generateVbtReportWord(report.id);
  writeFileSync(OUT, buf);
  console.log(`SMOKE_OK report=${report.id} bytes=${buf.length} ms=${Date.now() - t0} out=${OUT}`);
  await db.$disconnect();
}

main().catch((e) => { console.error("SMOKE_FAIL", e); process.exit(1); });
