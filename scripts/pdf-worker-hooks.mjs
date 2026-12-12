// Module-resolution hook for the PDF worker under node:
// - maps "@/lib/x" → <cwd>/src/lib/x (the app's tsconfig alias)
// - resolves extensionless relative/alias specifiers to .ts files
// Registered by pdf-worker-register.mjs (see gen-worker spawn).
import { existsSync } from "node:fs";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

export async function resolve(specifier, context, nextResolve) {
  if (specifier.startsWith("@/")) {
    const p = join(process.cwd(), "src", specifier.slice(2));
    for (const cand of [`${p}.ts`, `${p}.tsx`, p, join(p, "index.ts")]) {
      if (existsSync(cand)) return nextResolve(pathToFileURL(cand).href, context);
    }
  }
  try {
    return await nextResolve(specifier, context);
  } catch (e) {
    // Extensionless relative import (TS style) — try the .ts file.
    if (specifier.startsWith(".") && context.parentURL) {
      const base = new URL(".", context.parentURL).pathname;
      for (const cand of [join(base, `${specifier}.ts`), join(base, specifier, "index.ts")]) {
        if (existsSync(cand)) return nextResolve(pathToFileURL(cand).href, context);
      }
    }
    throw e;
  }
}
