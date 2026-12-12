// ─── Company-wide fixed "Reviewed By" identity ───
//
// M.Dharmaraj (ASNT NDT-ECT-Level-3) is the standard reviewer on EVERY
// Arun Tech report type: Piping/Pipeline, Tank, Vessel, Metro,
// VBT (incl. VPT/VCT/CBT variants), ECT and RFET. The name and
// designation below are the single source of truth:
//   • form models seed them as the default for new reports,
//   • form views show the Reviewed By name/designation read-only,
//   • server save routes force them onto every persisted state,
//   • PDF generators fall back to them when a stored value is empty.
//
// Prepared By and Approved By are NOT touched by this constant.
// Historical approved reports keep their stored reviewer values —
// this only standardises new saves and empty fields.

/** Fixed Reviewed By name shown on every report. */
export const REVIEWED_BY_NAME = "M.Dharmaraj";

/** Fixed Reviewed By designation shown on every report. */
export const REVIEWED_BY_DESIGNATION = "ASNT NDT-ECT-Level-3";
