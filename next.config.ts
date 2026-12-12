import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  outputFileTracingIncludes: {
    "/api/**/*": ["./assets/fonts/**/*"],
  },
  turbopack: {
    root: process.cwd(),
  },
  /* config options here */
  typescript: {
    ignoreBuildErrors: true,
  },
  reactStrictMode: false,
  // Allow the preview URL origin so Next.js doesn't treat HMR client
  // connections and same-origin API requests as cross-origin. Without
  // this, Chrome on the HTTPS preview URL sometimes refuses to send
  // the session cookie on API requests because it sees them as cross-
  // origin (preview-chat-*.space-z.ai vs localhost:3000).
  //
  // IMPORTANT: Next's dev origin matcher (blockCrossSite + matchWildcardDomain)
  // treats `*` as matching EXACTLY ONE hostname label, and rejects every
  // `/_next/*` request (chunks, RSC payloads, HMR) whose Origin header does
  // not match with HTTP 403/4xx. The real preview host can carry extra
  // labels (e.g. preview-chat-<id>.preview.space-z.ai), which the single-label
  // patterns below do NOT cover — that made every JS chunk request fail and
  // left the app stuck on "Loading..." (HMR still connects because websockets
  // are checked differently). `**.space-z.ai` matches any label depth under
  // the domain and is the actual fix; the older entries are kept for clarity.
  allowedDevOrigins: [
    "**.space-z.ai",
    "*.space-z.ai",
    "preview-chat-*.space-z.ai",
    "localhost",
    "localhost:3000",
    "127.0.0.1",
    "127.0.0.1:3000",
  ],
};

export default nextConfig;
