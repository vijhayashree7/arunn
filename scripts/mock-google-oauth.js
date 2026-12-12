// Mock Google identity provider for automated tests of the Google OAuth
// sign-in flow. Runs locally (default port 4761) and emulates exactly the
// three endpoints the app talks to:
//
//   GET  /auth?client_id&redirect_uri&state&login_hint  → 302 back to the
//        redirect_uri with ?code=<mock code>&state=<state echoed>
//   POST /token  (form-encoded: code, client_id, client_secret, code_verifier,
//        redirect_uri, grant_type) → JSON { id_token, access_token }
//   GET  /userinfo (Authorization: Bearer <access_token>) → JSON profile
//
// Identity model: the email is taken from login_hint (or the /issue query);
// the OIDC `sub` is derived deterministically from the email, so the same
// Google account is represented consistently across requests — which is
// what makes second-sign-in / linking tests possible.
//
// Failure injection (used by the test suite):
//   /issue?email=...&fail=token      → the code makes POST /token return 500
//   /issue?email=...&fail=userinfo   → /userinfo returns 500 (identity_unverified)
//   /issue?email=...&fail=unverified → id_token has email_verified=false
//   /issue?email=...&fail=noemail    → id_token has no email claim
//
// SECURITY: this server is a TEST HARNESS. It accepts the configured test
// client secret, mints unsigned id_tokens (the app validates claims via
// TLS + userinfo cross-check, not JWT signatures — see lib/google-oauth.ts),
// and never touches real Google accounts. It must never run in production.

const http = require("http");
const { URLSearchParams } = require("url");

const PORT = Number(process.env.MOCK_GOOGLE_PORT || 4761);
const CLIENT_ID = process.env.GOOGLE_CLIENT_ID || "test-client-id";
const CLIENT_SECRET = process.env.GOOGLE_CLIENT_SECRET || "test-client-secret";

const b64u = (obj) => Buffer.from(JSON.stringify(obj)).toString("base64url");
const subFor = (email) => "mocksub-" + Buffer.from(email).toString("base64url");

/** code → { sub, email, name, fail: "token"|"userinfo"|"unverified"|"noemail"|null } */
const codes = new Map();
/** access_token → profile, same lifecycle as its code */
const tokens = new Map();

function mintIdToken(profile, claimsOverride = {}) {
  const now = Math.floor(Date.now() / 1000);
  const claims = {
    iss: "https://accounts.google.com",
    aud: CLIENT_ID,
    exp: now + 600,
    iat: now,
    sub: profile.sub,
    email: profile.email,
    email_verified: true,
    name: profile.name,
    ...claimsOverride,
  };
  return `${b64u({ alg: "none" })}.${b64u(claims)}.`;
}

function issueCode(profile, fail = null) {
  const code = "mockcode-" + Math.random().toString(36).slice(2) + Date.now().toString(36);
  codes.set(code, { profile, fail });
  return code;
}

const server = http.createServer((req, res) => {
  const u = new URL(req.url, `http://localhost:${PORT}`);
  res.setHeader("Content-Type", "application/json");

  // ── GET /auth — emulate the consent screen (auto-approve) ──
  if (req.method === "GET" && u.pathname === "/auth") {
    if (u.searchParams.get("client_id") !== CLIENT_ID) {
      res.writeHead(400);
      return res.end(JSON.stringify({ error: "bad client_id" }));
    }
    const redirectUri = u.searchParams.get("redirect_uri");
    const state = u.searchParams.get("state");
    const email = (u.searchParams.get("login_hint") || "default.user@example.com").toLowerCase();
    const profile = { sub: subFor(email), email, name: email.split("@")[0] };
    const fail = u.searchParams.get("mockfail");
    const code = issueCode(profile, fail);
    const target = new URL(redirectUri);
    target.searchParams.set("code", code);
    target.searchParams.set("state", state);
    res.writeHead(302, { Location: target.toString() });
    return res.end();
  }

  // ── GET /issue — direct code issuance for the test suite ──
  if (req.method === "GET" && u.pathname === "/issue") {
    const email = (u.searchParams.get("email") || "").toLowerCase();
    if (!email) {
      res.writeHead(400);
      return res.end(JSON.stringify({ error: "email required" }));
    }
    const profile = {
      sub: subFor(email),
      email,
      name: u.searchParams.get("name") || email.split("@")[0],
    };
    const fail = u.searchParams.get("fail"); // token | userinfo | unverified | noemail
    const code = issueCode(profile, fail);
    return res.end(JSON.stringify({ code, sub: profile.sub }));
  }

  // ── POST /token — exchange the code (validates client secret) ──
  if (req.method === "POST" && u.pathname === "/token") {
    let body = "";
    req.on("data", (d) => (body += d));
    req.on("end", () => {
      const p = new URLSearchParams(body);
      const rec = codes.get(p.get("code"));
      if (!rec) {
        res.writeHead(400);
        return res.end(JSON.stringify({ error: "invalid_grant" }));
      }
      codes.delete(p.get("code"));
      if (
        p.get("client_id") !== CLIENT_ID ||
        p.get("client_secret") !== CLIENT_SECRET ||
        p.get("grant_type") !== "authorization_code"
      ) {
        res.writeHead(401);
        return res.end(JSON.stringify({ error: "invalid_client" }));
      }
      if (rec.fail === "token") {
        res.writeHead(500);
        return res.end(JSON.stringify({ error: "server_error" }));
      }
      const overrides = {};
      if (rec.fail === "unverified") overrides.email_verified = false;
      if (rec.fail === "noemail") { overrides.email = undefined; overrides.email_verified = undefined; }
      const idToken = mintIdToken(rec.profile, overrides);
      const accessToken = "mockat-" + Math.random().toString(36).slice(2);
      tokens.set(accessToken, rec);
      res.writeHead(200);
      res.end(JSON.stringify({ id_token: idToken, access_token: accessToken }));
    });
    return;
  }

  // ── GET /userinfo — profile bound to the access token ──
  if (req.method === "GET" && u.pathname === "/userinfo") {
    const auth = req.headers.authorization || "";
    const at = auth.startsWith("Bearer ") ? auth.slice(7) : "";
    const rec = tokens.get(at);
    if (!rec) {
      res.writeHead(401);
      return res.end(JSON.stringify({ error: "invalid_token" }));
    }
    tokens.delete(at);
    if (rec.fail === "userinfo") {
      res.writeHead(500);
      return res.end(JSON.stringify({ error: "server_error" }));
    }
    res.writeHead(200);
    return res.end(JSON.stringify({
      sub: rec.profile.sub,
      email: rec.profile.email,
      name: rec.profile.name,
    }));
  }

  res.writeHead(404);
  res.end(JSON.stringify({ error: "not_found" }));
});

server.listen(PORT, () =>
  console.log(`[mock-google] listening on :${PORT} (client_id=${CLIENT_ID})`),
);
