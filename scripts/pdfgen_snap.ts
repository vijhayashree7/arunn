// Repro with heap snapshot: spawns the worker under node with
// --heapsnapshot-signal=SIGUSR2, sends SIGUSR2 once the pass-1 body is
// done, then prints the snapshot path. usage: bun scripts/pdfgen_snap.ts
import { spawn } from "child_process";
import { readFileSync } from "fs";
import { join } from "path";

const payload = readFileSync("/tmp/last-pdf-payload.json");
const workerPath = join(process.cwd(), "src", "lib", "pdf", "gen-worker.ts");
const child = spawn(
  "node",
  [
    "--experimental-strip-types",
    "--import", "./scripts/pdf-worker-register.mjs",
    "--max-old-space-size=1100",
    "--heapsnapshot-signal=SIGUSR2",
    workerPath,
  ],
  { stdio: ["pipe", "pipe", "pipe"] },
);
let stderr = "";
let snapSent = false;
child.stderr.on("data", (c) => {
  stderr += c.toString();
  process.stderr.write(c);
  if (!snapSent && stderr.includes("body done (tocData=null)")) {
    snapSent = true;
    setTimeout(() => { try { child.kill("SIGUSR2"); } catch {} }, 250);
  }
});
const timer = setTimeout(() => {
  try { child.kill("SIGUSR2"); } catch {}
}, 120_000);
child.on("close", (code, sig) => {
  clearTimeout(timer);
  console.error(`\nworker exit code=${code} sig=${sig}`);
  const m = stderr.match(/Heapsnapshot written to (\S+)/);
  console.error(m ? `SNAPSHOT: ${m[1]}` : "no snapshot marker found");
  process.exit(0);
});
child.stdin.end(payload);
