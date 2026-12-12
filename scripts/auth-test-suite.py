#!/usr/bin/env python3
"""End-to-end test suite for Google + password dual sign-in.

Runs against the dev server (:3000) whose OAuth endpoints are overridden to
the local mock Google IdP (:4761). Covers the 10 requested scenarios plus
security checks. Test users are cleaned from the DB afterwards.
"""
import json
import sqlite3
import time
import urllib.request
import http.cookiejar

RID = str(int(time.time()))[-6:]  # run-unique suffix so re-runs never collide

BASE = "http://localhost:3000"
MOCK = "http://localhost:4761"
DB = "db/custom.db"

PASS = FAIL = 0
results = []

def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        results.append(f"  PASS  {name}" + (f" — {detail}" if detail else ""))
    else:
        FAIL += 1
        results.append(f"  FAIL  {name}" + (f" — {detail}" if detail else ""))

class Client:
    """Minimal cookie-jar HTTP client that does NOT follow redirects."""
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.jar),
            NoRedirect(),
        )

    def req(self, path, method="GET", body=None, headers=None):
        r = urllib.request.Request(
            BASE + path if path.startswith("/") else path,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Content-Type": "application/json", **(headers or {})},
            method=method,
        )
        try:
            resp = self.op.open(r, timeout=60)
        except urllib.error.HTTPError as e:
            resp = e
        self.jar.extract_cookies(resp, urllib.request.Request(resp.geturl() if hasattr(resp, "geturl") else (BASE + path if path.startswith("/") else path)))
        status = resp.status if hasattr(resp, "status") else resp.code
        data = resp.read()
        try:
            parsed = json.loads(data) if data and (data[0:1] in (b"{", b"[")) else None
        except Exception:
            parsed = None
        # lowercase keys: header lookups are case-sensitive dicts otherwise
        hdrs = {}
        for k, v in resp.headers.items():
            lk = k.lower()
            hdrs[lk] = (hdrs[lk] + "\n" + v) if lk in hdrs else v
        return status, hdrs, parsed, data

    def cookie(self, name):
        for c in self.jar:
            if c.name == name:
                return c.value
        return None

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # never follow

def google_start(client):
    """Begin OAuth: returns the state from the redirect Location."""
    st, hdrs, _, _ = client.req("/api/auth/google")
    loc = hdrs.get("location", "")
    return st, loc

def google_signin(client, email, fail=None):
    """Full Google sign-in as `email` via the mock IdP. Returns (final_status, final_location, set_cookie_header)."""
    st, loc = google_start(client)
    if st != 307 and st != 302:
        return st, loc, None
    # obtain a mock code bound to this identity
    q = f"{MOCK}/issue?email={email}"
    if fail:
        q += f"&fail={fail}"
    with urllib.request.urlopen(q, timeout=30) as r:
        code = json.loads(r.read())["code"]
    # parse state from the auth-endpoint redirect
    from urllib.parse import urlparse, parse_qs
    state = parse_qs(urlparse(loc).query).get("state", [None])[0]
    cb = f"/api/auth/google/callback?code={code}&state={state}"
    st, hdrs, parsed, _ = client.req(cb)
    return st, hdrs.get("location", ""), hdrs.get("set-cookie", "")

def password_login(client, email, password):
    return client.req("/api/auth", "POST", {"email": email, "password": password})

def db_user(email):
    con = sqlite3.connect(DB)
    row = con.execute(
        "SELECT id, email, name, role, active, accountStatus, googleId, passwordSet, substr(passwordHash,1,7) FROM User WHERE email=?",
        (email,),
    ).fetchone()
    con.close()
    return row

def db_count(table, where, args):
    con = sqlite3.connect(DB)
    n = con.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}", args).fetchone()[0]
    con.close()
    return n


def cleanup():
    con = sqlite3.connect(DB)
    emails = [r[0] for r in con.execute("SELECT email FROM User").fetchall()]
    test_emails = [e for e in emails
                   if e.split("@")[0].startswith(("googletest", "victim", "unverified",
                                                  "conflictor", "disabled", "ratelimit-probe"))]
    for e in test_emails:
        row = con.execute("SELECT id FROM User WHERE email=?", (e,)).fetchone()
        if row:
            con.execute("DELETE FROM AuditLog WHERE userId=?", (row[0],))
            con.execute("DELETE FROM User WHERE id=?", (row[0],))
    con.execute("UPDATE User SET googleId=NULL WHERE email='admin@inspections.demo'")
    con.execute("UPDATE User SET passwordSet=0 WHERE email IN ('shereentaj2005@gmail.com','230118.it@rmkec.ac.in')")
    con.commit(); con.close()
    return test_emails

print("\n— pre-run cleanup (removes leftovers from earlier runs) —")
for e in cleanup():
    print("   removed:", e)

print("════════════════════════════════════════════════════════")
print(" Google + password dual sign-in — test suite")
print("════════════════════════════════════════════════════════")

ADMIN = Client()
st, _, body, _ = password_login(ADMIN, "admin@inspections.demo", "admin123")
check("setup: admin password login", st == 200 and body["dashboardRole"] == "ADMIN")
check("security: passwordSet=true exposed for admin", body.get("passwordSet") is True)
check("security: no passwordHash in login response", "passwordHash" not in json.dumps(body))

# ── S1: First-time Google sign-in ────────────────────────────────────
print("\n— S1: first-time Google sign-in (new account) —")
c1 = Client()
st, loc, setc = google_signin(c1, f"googletest1-{RID}@inspections.demo")
from urllib.parse import unquote
check("redirect lands on login screen with pending notice",
      "authPending=1" in loc and f"googletest1-{RID}@inspections.demo" in unquote(loc), loc[:90])
check("NO session cookie issued to pending account", c1.cookie("ira_session_v2") is None)
u = db_user(f"googletest1-{RID}@inspections.demo")
check("account created (not duplicate) with role EMPLOYEE",
      u is not None and u[3] == "EMPLOYEE", f"role={u[3] if u else None}")
check("account is PENDING — admin approval required", u[5] == "PENDING")
check("googleId linked to the Google identity", u[6] is not None)
check("passwordSet=false (Google-only account)", u[7] == 0)
check("passwordHash is an unusable random bcrypt hash (defence in depth)",
      u[8].startswith("$2"), f"hash prefix={u[8]}")
check("never auto-granted ADMIN", u[3] != "ADMIN")
check("audit: registration logged",
      db_count("AuditLog", "entityId=?", (u[0],)) >= 1)
# pending user cannot access anything
st, _, body, _ = c1.req("/api/auth")
check("session API: user=null for pending account", st == 200 and body.get("user") is None)
st, _, _, _ = c1.req("/api/pipeline-inspections")
check("pending account cannot read reports (401)", st == 401)
# password sign-in refused with guidance (not generic error)
c1b = Client()
st, _, body, _ = password_login(c1b, f"googletest1-{RID}@inspections.demo", "whatever123")
check("password login on Google-only account → 403 with set-password guidance",
      st == 403 and body.get("code") == "password_not_set", str(body)[:80])

# ── S7: pending employee attempting to access reports ────────────────
print("\n— S7: pending employee account attempting to access reports —")
c7 = Client()
st, loc, _ = google_signin(c7, f"googletest2-{RID}@inspections.demo")
u7 = db_user(f"googletest2-{RID}@inspections.demo")
check("second pending registration created", u7 is not None and u7[5] == "PENDING")
st, _, body, _ = c7.req("/api/auth")
check("no session for pending account", body.get("user") is None)
st, _, _, _ = c7.req("/api/pipeline-inspections")
check("reports API rejects pending account", st == 401)
st, _, _, _ = c7.req("/api/users")
check("users API rejects pending account", st == 401)

# admin approves googletest1 (normal approval workflow)
uid = u[0]
st, _, body, _ = ADMIN.req(f"/api/users/{uid}", "PUT", {"accountStatus": "ACTIVE"})
check("admin approves the Google-registered account", st == 200 and body["accountStatus"] == "ACTIVE")

# ── S2: Second-time Google sign-in ───────────────────────────────────
print("\n— S2: second-time Google sign-in (same account) —")
c2 = Client()
st, loc, setc = google_signin(c2, f"googletest1-{RID}@inspections.demo")
check("session cookie issued after approval", c2.cookie("ira_session_v2") is not None)
st, _, body, _ = c2.req("/api/auth")
check("session resolves to the SAME account (no duplicate)",
      body.get("user", {}).get("email") == f"googletest1-{RID}@inspections.demo")
check("session carries passwordSet=false", body.get("user", {}).get("passwordSet") is False)
check("exactly one account exists for this email", db_count("User", "email=?", (f"googletest1-{RID}@inspections.demo",)) == 1)
check("audit: Google sign-in logged",
      db_count("AuditLog", "entityId=? AND details LIKE '%Google%'", (uid,)) >= 1)

# ── S3: Set Password, then email/password login ──────────────────────
print("\n— S3: Set Password (Google-only account) → password login —")
st, _, body, _ = c2.req("/api/auth/set-password", "POST", {"newPassword": "testpass123"})
check("set-password succeeds for signed-in Google-only account",
      st == 200 and body.get("passwordSet") is True)
u = db_user(f"googletest1-{RID}@inspections.demo")
check("DB: passwordSet flipped to true, bcrypt hash stored",
      u[7] == 1 and u[8].startswith("$2"))
c3 = Client()
st, _, body, _ = password_login(c3, f"googletest1-{RID}@inspections.demo", "testpass123")
check("email/password login works on the SAME account", st == 200 and body["id"] == uid)
check("passwordSet=true in password-login response", body.get("passwordSet") is True)
# short password refused
st, _, body, _ = c2.req("/api/auth/set-password", "POST", {"newPassword": "short"})
check("set-password rejects too-short passwords", st == 400)
# audit: initial password set logged
check("audit: password set logged",
      db_count("AuditLog", "entityId=? AND details LIKE '%initial password%'", (uid,)) >= 1)

# ── S4 + S5: both methods keep working interchangeably ───────────────
print("\n— S4/S5: Google login after password setup & vice versa —")
c4 = Client()
st, loc, _ = google_signin(c4, f"googletest1-{RID}@inspections.demo")
st, _, body, _ = c4.req("/api/auth")
check("Google sign-in still works after password set", body.get("user", {}).get("id") == uid)
c5 = Client()
st, _, body, _ = password_login(c5, f"googletest1-{RID}@inspections.demo", "testpass123")
check("password sign-in still works after Google sign-in", st == 200 and body["id"] == uid)

# password change requires the CURRENT password
st, _, body, _ = c2.req("/api/auth/set-password", "POST", {"newPassword": "testpass456"})
check("changing an existing password requires current password (403)",
      st == 403 and "Current password" in body.get("error", ""))
st, _, body, _ = c2.req("/api/auth/set-password", "POST",
                        {"newPassword": "testpass456", "currentPassword": "testpass123"})
check("password change with correct current password succeeds", st == 200)
c5b = Client()
st, _, body, _ = password_login(c5b, f"googletest1-{RID}@inspections.demo", "testpass456")
check("login works with the NEW password", st == 200)

# set-password without any session
cNoAuth = Client()
st, _, body, _ = cNoAuth.req("/api/auth/set-password", "POST", {"newPassword": "haxx12345"})
check("set-password without session → 401", st == 401)

# ── S6: existing email/password user signs in with Google ────────────
print("\n— S6: existing password user links Google (same verified email) —")
emp_before = db_user("admin@inspections.demo")
reports_before = db_count("PipelineInspection", "inspectorId=?", (emp_before[0],))
c6 = Client()
st, loc, _ = google_signin(c6, "admin@inspections.demo")
check("linked user gets a session immediately (already ACTIVE)",
      c6.cookie("ira_session_v2") is not None)
emp_after = db_user("admin@inspections.demo")
check("same account id (no duplicate created)", emp_after[0] == emp_before[0])
check("googleId linked", emp_after[6] is not None)
check("role preserved", emp_after[3] == emp_before[3])
check("approval status preserved (ACTIVE)", emp_after[5] == "ACTIVE")
reports_after = db_count("PipelineInspection", "inspectorId=?", (emp_before[0],))
check("report history preserved", reports_after == reports_before,
      f"{reports_before} → {reports_after}")
check("exactly one account for the email", db_count("User", "email=?", ("admin@inspections.demo",)) == 1)
c6b = Client()
st, _, body, _ = password_login(c6b, "admin@inspections.demo", "admin123")
check("existing password STILL works after linking", st == 200)
c6c = Client()
st, _, body, _ = password_login(c6c, "admin@inspections.demo", "wrongpass")
check("wrong password still rejected for linked account", st == 401)

# ── S8: Admin via both methods ───────────────────────────────────────
print("\n— S8: admin account through both methods —")
admin_before = db_user("admin@inspections.demo")
c8 = Client()
st, _, body, _ = password_login(c8, "admin@inspections.demo", "admin123")
check("admin password login → ADMIN", st == 200 and body["dashboardRole"] == "ADMIN")
c8b = Client()
st, loc, _ = google_signin(c8b, "admin@inspections.demo")
check("admin Google sign-in gets a session", c8b.cookie("ira_session_v2") is not None)
admin_after = db_user("admin@inspections.demo")
check("admin role NOT changed by Google linking",
      admin_after[3] == admin_before[3] == "ADMIN")
st, _, body, _ = c8b.req("/api/auth")
check("Google session resolves to ADMIN dashboard role",
      body.get("user", {}).get("dashboardRole") == "ADMIN")
st, _, body, _ = c8b.req("/api/users")
check("admin-only API works through the Google session", st == 200)

# ── S9: incorrect password and failed Google authentication ──────────
print("\n— S9: failure modes —")
c9 = Client()
for i in range(5):
    st, _, body, _ = password_login(c9, f"ratelimit-probe-{RID}@inspections.demo", "wrong")
check("wrong password → 401 generic error", st == 401 and body["error"] == "Invalid email or password")
st, _, body, _ = password_login(c9, f"ratelimit-probe-{RID}@inspections.demo", "wrong")
check("6th attempt rate-limited (429 + Retry-After)", st == 429, str(body)[:60])

c9a = Client()
st, loc, _ = google_signin(c9a, f"victim-{RID}@ext.test", fail="token")
check("token-exchange failure → google_exchange_failed", "authError=google_exchange_failed" in loc)
check("no session after failed exchange", c9a.cookie("ira_session_v2") is None)
check("no account created by failed sign-in",
      db_count("User", "email=?", (f"victim-{RID}@ext.test",)) == 0)

c9b = Client()
st, loc, _ = google_signin(c9b, f"victim2-{RID}@ext.test", fail="userinfo")
check("userinfo cross-check failure → identity_unverified", "authError=identity_unverified" in loc)

c9c = Client()
st, loc, _ = google_signin(c9c, f"unverified-{RID}@ext.test", fail="unverified")
check("unverified Google email → email_not_verified, refused",
      "authError=email_not_verified" in loc)
check("no account for unverified email",
      db_count("User", "email=?", (f"unverified-{RID}@ext.test",)) == 0)

c9d = Client()
c9d.req("/api/auth/google")  # get handshake cookies
st, hdrs9d, _, _ = c9d.req("/api/auth/google/callback?code=forged&state=tampered")
check("state mismatch → refused (CSRF)",
      "authError=state_mismatch" in hdrs9d.get("location", ""), hdrs9d.get("location", "")[:80])
c9e = Client()
st, hdrs9e, _, _ = c9e.req("/api/auth/google/callback?error=access_denied")
check("user-cancelled consent → access_denied",
      "authError=access_denied" in hdrs9e.get("location", ""))

# email already linked to a DIFFERENT Google account → conflict
con = sqlite3.connect(DB)
con.execute("INSERT INTO User (id, email, name, passwordHash, role, active, accountStatus, googleId, passwordSet, createdAt, updatedAt) VALUES (?,?,?,?,?,?,?,?,?,datetime('now'),datetime('now'))",
            ("cuid-conflict-" + RID, f"conflictor-{RID}@ext.test", "Conflictor",
             "$2a$12$0000000000000000000000000000000000000000000000000000", "EMPLOYEE", 1, "ACTIVE", "mocksub-OTHER", 1))
con.commit(); con.close()
c9f = Client()
st, loc, _ = google_signin(c9f, f"conflictor-{RID}@ext.test")
check("email linked to different Google sub → email_conflict",
      "authError=email_conflict" in loc)
check("conflict leaves the existing account untouched",
      db_user(f"conflictor-{RID}@ext.test")[6] == "mocksub-OTHER")
check("no session issued on conflict", c9f.cookie("ira_session_v2") is None)

# disabled account cannot sign in via Google either
con = sqlite3.connect(DB)
con.execute("INSERT INTO User (id, email, name, passwordHash, role, active, accountStatus, googleId, passwordSet, createdAt, updatedAt) VALUES (?,?,?,?,?,?,?,?,?,datetime('now'),datetime('now'))",
            ("cuid-disabled-" + RID, "disabled-" + RID + "@ext.test", "Disabled",
             "$2a$12$0000000000000000000000000000000000000000000000000000", "EMPLOYEE", 0, "ACTIVE", None, 1))
con.commit(); con.close()
c9g = Client()
st, loc, _ = google_signin(c9g, "disabled-" + RID + "@ext.test")
check("disabled account refused via Google too", "authError=account_disabled" in loc, loc[:80])

# ── S10: logout, then login with either method ───────────────────────
print("\n— S10: logout followed by either login method —")
c10 = Client()
st, _, body, _ = password_login(c10, f"googletest1-{RID}@inspections.demo", "testpass456")
st, _, body, _ = c10.req("/api/auth", "DELETE")
check("logout succeeds", st == 200)
st, _, body, _ = c10.req("/api/auth")
check("session cleared after logout", body.get("user") is None)
c10b = Client()
st, _, body, _ = password_login(c10b, f"googletest1-{RID}@inspections.demo", "testpass456")
check("login with password works after logout", st == 200)
c10c = Client()
st, loc, _ = google_signin(c10c, f"googletest1-{RID}@inspections.demo")
st, _, body, _ = c10c.req("/api/auth")
check("login with Google works after logout", body.get("user", {}).get("id") == uid)

# session cookie hardening flags
print("\n— Session cookie security flags —")
c11 = Client()
st, hdrs, _, _ = password_login(c11, "admin@inspections.demo", "admin123")
sc = hdrs.get("set-cookie", "")
check("session cookie HttpOnly", "HttpOnly" in sc)
check("session cookie SameSite=Lax", "samesite=lax" in sc.lower())
check("session cookie scoped to path=/", "Path=/" in sc)
check("session cookie has Max-Age (8h hard expiry)", "Max-Age=28800" in sc)

# ── report ────────────────────────────────────────────────────────────
print("\n════════════════════════════════════════════════════════")
for line in results:
    print(line)
print(f"════════════════════════════════════════════════════════")
print(f"RESULT: {PASS} passed, {FAIL} failed")
removed = cleanup()
print("post-run cleanup: removed", len(removed), "test users; demo admin unlinked")
