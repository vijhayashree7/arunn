// Reproduce the worker standalone with the route's captured payload and
// sample RSS while it runs. usage: bun scripts/pdfgen_payload_repro.ts
import { spawn } from "child_process";
import { readFileSync } from "fs";
import { join } from "path";

const payload = readFileSync("/tmp/last-pdf-payload.json");
const workerPath = join(process.cwd(), "src", "lib", "pdf", "gen-worker.ts");

// Sample THIS process tree's RSS every 500 ms from a sub-shell we keep
// printing to stderr alongside the worker's own output.
const sampler = spawn("bash", ["-c", `for i in $(seq 1 600); do ps -eo rss,comm | awk '$2=="bun"||$2=="node"{s+=$1} END {print "RSS_ALL_MB="s/1024}'; sleep 0.5; done`], { stdio: ["ignore", "pipe", "inherit"] });
sampler.stdout.on("data", (d) => process.stderr.write(d));

const child = spawn("node", ["--experimental-strip-types", "--max-old-space-size=1100", "--import", "./scripts/pdf-worker-register.mjs", workerPath], { stdio: ["pipe", "pipe", "pipe"] });
const chunks: Buffer[] = [];
let stderr = "";
child.stdout.on("data", (c: Buffer) => chunks.push(c));
child.stderr.on("data", (c: Buffer) => { stderr += c.toString(); process.stderr.write("[wk] " + c.toString()); });
child.on("close", (code, sig) => {
  console.error(`\nworker exit code=${code} sig=${sig} pdf=${chunks.length}B stderrTail=${stderr.slice(-300)}`);
  sampler.kill();
  process.exit(0);
});
child.stdin.end(payload);
