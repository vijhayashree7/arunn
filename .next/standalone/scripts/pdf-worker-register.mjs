// Registers the resolve hooks (module.register takes a specifier string).
import { register } from "node:module";

// Absolute file-URL specifier — avoids every parent-URL quirk.
register(new URL("./pdf-worker-hooks.mjs", import.meta.url).href);
