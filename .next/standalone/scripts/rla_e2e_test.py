#!/usr/bin/env python3
"""End-to-end live test of the new RLA module against the running dev server.

1. login → session token
2. GET /api/rla (list, initially empty for admin)
3. POST /api/rla (create first-page report)
4. POST /api/rla/[id]/upload (main image from storage/photos)
5. PUT /api/rla/[id] (sign-off details)
6. GET /api/rla/[id]/pdf → save to /tmp
7. GET image bytes back (editor preview source)
8. Workflow: submit → approve (admin) → PDF frozen
"""
import json, http.cookiejar, urllib.request, uuid, os, sys

BASE = "http://localhost:3000"
jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

def call(method, path, data=None, raw_body=None, headers=None, expect_json=True):
    hdrs = {"Authorization": f"Bearer {TOK}"}
    if headers: hdrs.update(headers)
    body = None
    if data is not None:
        body = json.dumps(data).encode(); hdrs["Content-Type"] = "application/json"
    if raw_body is not None:
        body = raw_body
    req = urllib.request.Request(BASE + path, data=body, headers=hdrs, method=method)
    res = op.open(req, timeout=180)
    payload = res.read()
    return res, (json.loads(payload) if expect_json and payload else payload)

# 1. login (session token comes back as the ira_session_v2 cookie)
res = op.open(urllib.request.Request(BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
res.read()
TOK = next((c.value for c in jar if c.name == "ira_session_v2"), None)
assert TOK, "no session cookie returned"
print("1. login OK")

# 2. list
_, items = call("GET", "/api/rla")
print(f"2. GET /api/rla → {len(items['items'])} existing RLA reports")

# 3. create
clients = call("GET", "/api/clients")[1]["items"]
client = clients[0]
num = f"ATL/RLA-TEST/{uuid.uuid4().hex[:6].upper()}"
_, created = call("POST", "/api/rla", data={
    "reportType": "RLA_FIRST_PAGE", "clientId": client["id"],
    "reportNumber": num, "location": "Test Plant — Unit 1", "inspectorName": "QA Tester",
})
rid = created["id"]
print(f"3. POST /api/rla → created {created['reportNumber']} (client: {client['name']})")

# 4. upload main image (a real inspection photo from storage)
photos = sorted(os.listdir("/home/z/my-project/storage/photos"))
photo = next(p for p in photos if p.lower().endswith((".jpg", ".jpeg", ".png")))
img_bytes = open(f"/home/z/my-project/storage/photos/{photo}", "rb").read()
mime = "image/png" if photo.lower().endswith(".png") else "image/jpeg"
boundary = uuid.uuid4().hex
parts = [
    f"--{boundary}\r\nContent-Disposition: form-data; name=\"kind\"\r\n\r\nmain\r\n".encode(),
    (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{photo}\"\r\n"
     f"Content-Type: {mime}\r\n\r\n").encode(),
    img_bytes, f"\r\n--{boundary}--\r\n".encode(),
]
res, up = call("POST", f"/api/rla/{rid}/upload", raw_body=b"".join(parts), headers={
    "Content-Type": f"multipart/form-data; boundary={boundary}"})
assert up["ok"] and up["formState"], "upload failed"
main_path = json.loads(up["formState"])["mainImagePath"] if isinstance(up["formState"], str) else up["formState"]["mainImagePath"]
print(f"4. POST upload main image ({photo}, {len(img_bytes)//1024} KB) → {os.path.basename(main_path)}")

# 5. save sign-off details
form_state = {
    "mainImagePath": main_path,
    "inspectedBy": {"name": "R. Kumar", "designation": "NDT Level II", "date": "2026-12-04", "signaturePath": None},
    "reviewedBy": {"name": "S. Sheerentaj", "designation": "QA Manager", "date": "2026-12-04", "signaturePath": None},
    "approvedBy": {"name": "A. Arun", "designation": "General Manager", "date": "2026-12-04", "signaturePath": None},
}
_, upd = call("PUT", f"/api/rla/{rid}", data={"formState": form_state})
print("5. PUT sign-off details → saved")

# 6. export PDF
res, pdf = call("GET", f"/api/rla/{rid}/pdf", expect_json=False)
open("/tmp/rla-test.pdf", "wb").write(pdf)
print(f"6. GET pdf → {len(pdf)//1024} KB → /tmp/rla-test.pdf")

# 7. image bytes back (what the editor <img> uses)
res, img = call("GET", f"/api/rla/{rid}/upload?kind=main", expect_json=False)
print(f"7. GET image bytes → {len(img)//1024} KB ({res.headers['Content-Type']})")

# 8. workflow submit → approve
_, sub = call("POST", f"/api/rla/{rid}/actions", data={"action": "submit"})
print(f"8a. submit → {sub['status']}")
_, appr = call("POST", f"/api/rla/{rid}/actions", data={"action": "approve", "approvalNotes": "e2e test"})
print(f"8b. approve → {appr['status']}, pdfPath: {os.path.basename(appr['pdfPath'])}")
# reset to Draft for continued manual testing by the user? Keep Approved (proves workflow).
print("\nRLA E2E TEST PASSED — report id:", rid)
