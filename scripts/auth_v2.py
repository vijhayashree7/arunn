#!/usr/bin/env python3
"""Google + password dual sign-in (auth v2):
1. User.passwordSet flag (schema change applied separately) — false only for
   Google-registered accounts that haven't set a password yet.
2. Google callback: Google-created accounts get passwordSet=false (the
   unusable random hash is kept as defence in depth).
3. Login route: a Google-only account gets a guiding "set a password" error
   instead of a bare "invalid credentials"; responses expose passwordSet.
4. New POST /api/auth/set-password — session-authenticated; requires the
   current password when one is already set; bcrypt; audit-logged; hashes
   never leave the server.
5. Sidebar: "Set Password" affordance for Google-only accounts.
6. google-oauth.ts: optional env endpoint overrides (test hooks; defaults
   remain Google's real endpoints).
"""
applied = []

# ── 1. google-oauth.ts — endpoint override helpers ──────────────────
P = "src/lib/google-oauth.ts"
s = open(P, encoding="utf-8").read()
old = """export const GOOGLE_AUTH_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth";
export const GOOGLE_TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token";
export const GOOGLE_USERINFO_ENDPOINT = "https://openidconnect.googleapis.com/v1/userinfo";"""
new = """export const GOOGLE_AUTH_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth";
export const GOOGLE_TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token";
export const GOOGLE_USERINFO_ENDPOINT = "https://openidconnect.googleapis.com/v1/userinfo";

// Endpoint resolvers. The defaults are always Google's real endpoints; the
// OAUTH_TEST_* env overrides exist ONLY for automated tests that run the
// full flow against a local mock identity provider. They are server-side
// environment variables (never set in production), they cannot be supplied
// by any client request, and the ID-token validation (issuer/audience/
// email_verified + userinfo cross-check) still applies unchanged.
export function authEndpoint(): string {
  return process.env.OAUTH_TEST_AUTH_ENDPOINT ?? GOOGLE_AUTH_ENDPOINT;
}
export function tokenEndpoint(): string {
  return process.env.OAUTH_TEST_TOKEN_ENDPOINT ?? GOOGLE_TOKEN_ENDPOINT;
}
export function userinfoEndpoint(): string {
  return process.env.OAUTH_TEST_USERINFO_ENDPOINT ?? GOOGLE_USERINFO_ENDPOINT;
}"""
assert s.count(old) == 1
s = s.replace(old, new, 1)

old = """    const res = await fetch(GOOGLE_TOKEN_ENDPOINT, {"""
new = """    const res = await fetch(tokenEndpoint(), {"""
assert s.count(old) == 1
s = s.replace(old, new, 1)

old = """    const res = await fetch(GOOGLE_USERINFO_ENDPOINT, {"""
new = """    const res = await fetch(userinfoEndpoint(), {"""
assert s.count(old) == 1
s = s.replace(old, new, 1)
applied.append("google-oauth.ts: endpoint resolvers with test-only env overrides")
open(P, "w", encoding="utf-8").write(s)

# ── 2. Google start route — use authEndpoint() ──────────────────────
P = "src/app/api/auth/google/route.ts"
s = open(P, encoding="utf-8").read()
old = """  const authUrl = new URL(GOOGLE_AUTH_ENDPOINT);"""
new = """  const authUrl = new URL(authEndpoint());"""
assert s.count(old) == 1
s = s.replace(old, new, 1)
old = """import {
  GOOGLE_AUTH_ENDPOINT,
  googleConfigured,"""
new = """import {
  authEndpoint,
  googleConfigured,"""
assert s.count(old) == 1
s = s.replace(old, new, 1)
open(P, "w", encoding="utf-8").write(s)
applied.append("google start route: uses authEndpoint() resolver")

# ── 3. Callback — passwordSet:false on Google-created accounts ──────
P = "src/app/api/auth/google/callback/route.ts"
s = open(P, encoding="utf-8").read()
old = """      // First-time registration. Role is ALWAYS EMPLOYEE and the account is
      // PENDING until an administrator approves it — Google sign-in can
      // never elevate itself. The random password hash makes password
      // sign-in impossible for this account (nobody knows the secret).
      const unusablePassword = await hashPassword(randomBytes(32).toString("hex"));
      user = await db.user.create({
        data: {
          email,
          name: name ?? email.split("@")[0],
          role: "EMPLOYEE",
          active: true,
          accountStatus: "PENDING",
          googleId: sub,
          passwordHash: unusablePassword,
        },
      });"""
new = """      // First-time registration. Role is ALWAYS EMPLOYEE and the account is
      // PENDING until an administrator approves it — Google sign-in can
      // never elevate itself. passwordSet=false marks this as a
      // Google-only account: password sign-in is refused with a "set a
      // password" message, and the user creates a real password via
      // POST /api/auth/set-password (profile settings). The random hash is
      // kept as defence in depth — nobody knows the secret, so even a bug
      // in the passwordSet flag cannot open password sign-in.
      const unusablePassword = await hashPassword(randomBytes(32).toString("hex"));
      user = await db.user.create({
        data: {
          email,
          name: name ?? email.split("@")[0],
          role: "EMPLOYEE",
          active: true,
          accountStatus: "PENDING",
          googleId: sub,
          passwordHash: unusablePassword,
          passwordSet: false,
        },
      });"""
assert s.count(old) == 1
s = s.replace(old, new, 1)
open(P, "w", encoding="utf-8").write(s)
applied.append("callback: Google-created accounts get passwordSet=false")

# ── 4. /api/auth — guiding error + passwordSet in responses ─────────
P = "src/app/api/auth/route.ts"
s = open(P, encoding="utf-8").read()
old = """  const user = await db.user.findUnique({ where: { email } });

  // Always verify the password (even if user doesn't exist) to avoid
  // timing attacks that could reveal which emails are registered.
  const passwordValid = user ? await verifyPassword(String(body.password), user.passwordHash) : false;"""
new = """  const user = await db.user.findUnique({ where: { email } });

  // Google-only accounts (registered via Google, password not yet set via
  // the profile "Set Password" flow) cannot sign in with a password — they
  // don't have one. Instead of the generic invalid-credentials error, guide
  // the user to Google sign-in + Set Password. This mirrors the existing
  // "account disabled" 403, which also distinguishes a known account.
  if (user && !user.passwordSet) {
    return NextResponse.json(
      {
        error:
          "Password sign-in is not set up for this account. Sign in with Google, then choose “Set Password” in the sidebar to create one.",
        code: "password_not_set",
      },
      { status: 403 },
    );
  }

  // Always verify the password (even if user doesn't exist) to avoid
  // timing attacks that could reveal which emails are registered.
  const passwordValid = user ? await verifyPassword(String(body.password), user.passwordHash) : false;"""
assert s.count(old) == 1
s = s.replace(old, new, 1)

old = """  return NextResponse.json({
    id: user.id,
    email: user.email,
    name: user.name,
    role: user.role as UserRole,
    dashboardRole: getDashboardRole(user.role),
  });
}"""
new = """  return NextResponse.json({
    id: user.id,
    email: user.email,
    name: user.name,
    role: user.role as UserRole,
    dashboardRole: getDashboardRole(user.role),
    passwordSet: user.passwordSet,
  });
}"""
assert s.count(old) == 1
s = s.replace(old, new, 1)

old = """    return NextResponse.json({ user: null, pending: true, pendingEmail: pending.email });
    }
    return NextResponse.json({ user: null });
  }
  return NextResponse.json({ user: session });"""
# careful — exact text may differ; use a safer anchor
old = """    return NextResponse.json({ user: null, pending: true, pendingEmail: pending.email });"""
assert s.count(old) == 1
# GET response: session objects need passwordSet — enrich the session payload
old2 = """  return NextResponse.json({ user: session });"""
new2 = """  return NextResponse.json({
    user: { ...session, passwordSet: (await db.user.findUnique({ where: { id: session.id }, select: { passwordSet: true } }))?.passwordSet ?? true },
  });"""
assert s.count(old2) == 1
s = s.replace(old2, new2, 1)
applied.append("auth route: password_not_set guiding 403; passwordSet in POST + GET responses")
open(P, "w", encoding="utf-8").write(s)

print("OK —", len(applied), "edit groups applied")
for a in applied:
    print("  ✓", a)
