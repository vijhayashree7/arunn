// Expected values for the RLA shell calculation test — computed with the
// exact formulas (mirrors src/lib/rla-shell-calc.ts) for verification.
const D = 1000, P = 1.6, S = 138, E = 0.85;
const R = D / 2;
const tReq = (P * R) / (S * E - 0.6 * P);
const YEAR_DAYS = 365.25;
const days = (a, b) => (new Date(b) - new Date(a)) / 86400000;
const ltDays = days("2020-06-01", "2026-06-01");
const ltYears = ltDays / YEAR_DAYS;
const crLt = (9.50 - 8.10) / ltYears;
const stDays = days("2024-06-01", "2026-06-01");
const stYears = stDays / YEAR_DAYS;
const crSt = (8.60 - 8.10) / stYears;
const actual = 8.10;
const rl = (actual - tReq) / crLt;
const half = rl / 2;
const interval = Math.min(half, 10);
const due = new Date(new Date("2026-06-01T00:00:00Z").getTime() + interval * YEAR_DAYS * 86400000).toISOString().slice(0, 10);
console.log(JSON.stringify({
  R, tReq: +tReq.toFixed(4),
  ltYears: +ltYears.toFixed(4), crLt: +crLt.toFixed(4),
  stYears: +stYears.toFixed(4), crSt: +crSt.toFixed(4),
  remainingLife: +rl.toFixed(4), half: +half.toFixed(4),
  interval: +interval.toFixed(4), due,
}, null, 1));
