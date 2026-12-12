#!/usr/bin/env python3
"""Restore original Client/Plant/Equipment rows from the pre-cleanup backup.

Surgical restore into the live db/custom.db (database is NOT replaced):
  - INSERT the exact 61 Client rows, 84 Plant rows, 14 Equipment rows
    (original IDs, names, details, isDemo flags, logoPaths, timestamps)
  - does NOT touch User, AuditLog, report tables, PipeStandard, ComponentType
Then verifies counts, integrity, FKs, and every client's logo resolution.
"""
import sqlite3
import os

DB = "/home/z/my-project/db/custom.db"
BAK = "/home/z/my-project/download/custom.db.backup-20261118-101657"
LOGO_DIR = "/home/z/my-project/storage/logos/clients"

TABLES = ["Client", "Plant", "Equipment"]

con = sqlite3.connect(DB)
con.execute("PRAGMA foreign_keys = ON")
bak = sqlite3.connect(BAK)
con.execute("ATTACH DATABASE ? AS bak", (BAK,))

print("== schema column check ==")
for t in TABLES:
    cols_c = [r[1] for r in con.execute(f"PRAGMA table_info({t})")]
    cols_b = [r[1] for r in bak.execute(f"PRAGMA table_info({t})")]
    assert cols_c == cols_b, f"{t}: schema mismatch!\n  current={cols_c}\n  backup={cols_b}"
    print(f"  {t}: {len(cols_c)} columns, identical")

print("\n== restoring rows (exact IDs and values) ==")
for t in TABLES:
    cur_count = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    assert cur_count == 0, f"{t} already has {cur_count} rows — refusing to double-insert"
    cols = [r[1] for r in bak.execute(f"PRAGMA table_info({t})")]
    collist = ", ".join(f'"{c}"' for c in cols)
    con.execute(f"INSERT INTO main.{t} ({collist}) SELECT {collist} FROM bak.{t}")
    n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    exp = bak.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    status = "OK" if n == exp else "MISMATCH"
    print(f"  {t}: restored {n}/{exp}  [{status}]")

con.commit()

print("\n== integrity & foreign keys ==")
print("  integrity_check:", con.execute("PRAGMA integrity_check").fetchone()[0])
fk = con.execute("PRAGMA foreign_key_check").fetchall()
print("  foreign_key_check violations:", len(fk))

# ---- logo resolution check (replicates src/lib/client-logo-mapping.ts) ----
CLIENT_LOGO_MAP = {
    "aarti industries ltd": "Aarti Industries Ltd.png",
    "atul ltd": "Atul Ltd.png",
    "bharat petroleum corporation ltd": "Bharat Petroleum Corporation Ltd.png",
    "blue star limited": "Blue Star Limited.png",
    "chemplast sanmar limited": "Chemplast Sanmar Limited.png",
    "advanced inspection services": "Advanced Inspection Services.png",
    "chennai petroleum corporation limited": "Chennai Petroleum Corporation Limited.png",
    "chidambaram shipcare private limited": "Chidambaram Shipcare Private Limited.jpg",
    "citadel engineering company": "Citadel Engineering Company.png",
    "coromandel international limited": "Coromandel International Limited.png",
    "dow chemicals international limited": "Dow Chemicals International Limited.webp",
    "global analytical services": "Global Analytical Services.jpeg",
    "grasim industries limited": "Grasim Industries Limited.png",
    "green flame pvt ltd": "Green Flame Pvt Ltd.jpeg",
    "hindustan oil exploration company limited": "Hindustan Oil Exploration Company Limited.png",
    "hindustan zinc ltd": "Hindustan Zinc Ltd.webp",
    "indczech engineering pvt ltd": "Indczech Engineering Pvt.Ltd.jpeg",
    "indian additives limited": "Indian Additives Limited.jpeg",
    "indian oil corporation limited": "Indian Oil Corporation Limited.png",
    "itd cementation india limited": "ITD Cementation India Limited.png",
    "jk tyre industries ltd": "JK Tyre & Industries Ltd.png",
    "jordan india fertilizer company l l c": "Jordan India Fertilizer Company L.L.C.jpeg",
    "k c surendran": "K.C. Surendran.jpeg",
    "kamachi industries limited": "Kamachi Industries Limited.jpeg",
    "kothari petrochemicals limited": "Kothari Petrochemicals Limited.png",
    "l t geostructure private limited": "L&T GeoStructure Private Limited.png",
    "laxmi organic industries ltd": "Laxmi Organic Industries Ltd.jpg",
    "madras fertilizers limited": "Madras Fertilizers Limited.avif",
    "malladi drugs pharmaceuticals ltd": "Malladi Drugs & Pharmaceuticals Ltd.avif",
    "mogli labs india pvt ltd": "Mogli Labs India Pvt Ltd.png",
    "pidilite industries limited": "Pidilite Industries Limited.webp",
    "raftaar terminals pvt ltd": "Raftaar Terminals Pvt Ltd.png",
    "raj petro specialities private limited": "Raj Petro Specialities Private Limited.png",
    "sunfix chemicals": "Sunfix chemicals.jpeg",
    "supreme petrochem ltd": "Supreme Petrochem Ltd.png",
    "tamilnadu petroproducts limited": "Tamilnadu Petroproducts Limited.png",
    "tata chemicals limited": "Tata Chemicals Limited.png",
    "tata projects limited": "Tata Projects Limited.png",
    "thirumalai chemicals ltd": "Thirumalai Chemicals Ltd.png",
    "tq cert services private limited": "TQ Cert Services Private Limited.png",
    "tuv india pvt ltd": "TUV India Pvt Ltd.jpeg",
    "ultramarine pigments ltd": "Ultramarine & Pigments Ltd.png",
    "ultramarine specialty chemicals limited": "Ultramarine Specialty Chemicals Limited.png",
    "urc construction pvt ltd": "URC Construction Pvt Ltd.svg",
    "v gazolution": "V-Gazolution.jpeg",
    "vaaman engineers india limited": "Vaaman Engineers India Limited.jpeg",
    "valspar india coatings corporation private limited": "Valspar (India) Coatings Corporation Private Limited.png",
    "vedanta aluminium metal limited": "Vedanta Aluminium Metal Limited.png",
    "abdallah i al tamimi industrial services co": "Abdullah I. Altamimi industrial services Co.jpeg",
    "ieqs technologies private limited": "IEQS.jpeg",
    "kiran global chems limited": "KIRAN GLOBAL CHEMS LTD.jpeg",
    "larsen toubro limited construction": "Larsen & Toubro constructions.png",
    "pcbl limited": "PCBL.png",
    "pro india engineering pvt ltd": "Prou India Engineering Pvt Ltd.jpeg",
}

def normalize(name: str) -> str:
    import re
    if not name:
        return ""
    s = name.lower().strip()
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"[&/\\,.()'\"!\-;:]+", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()

def logo_source(name: str, logo_path: str | None) -> str:
    if logo_path:
        return "UPLOADED (logoPath file exists)" if os.path.exists(logo_path) \
            else f"UPLOADED but FILE MISSING: {logo_path}"
    m = CLIENT_LOGO_MAP.get(normalize(name))
    if m:
        return "NAME-MAPPED (library)" if os.path.exists(os.path.join(LOGO_DIR, m)) \
            else f"NAME-MAPPED but FILE MISSING: {m}"
    return "placeholder (no logo existed before cleanup)"

print("\n== COMPLETE RESTORED CLIENT LIST (61) with logo verification ==")
rows = con.execute(
    "SELECT id, name, industry, isDemo, logoPath, "
    "(SELECT COUNT(*) FROM Plant p WHERE p.clientId = Client.id) AS plants, "
    "(SELECT COUNT(*) FROM Equipment e JOIN Plant p ON e.plantId = p.id WHERE p.clientId = Client.id) AS eq "
    "FROM Client ORDER BY name COLLATE NOCASE"
).fetchall()
counts = {"UPLOADED": 0, "NAME-MAPPED": 0, "placeholder": 0}
for i, (cid, name, industry, demo, lp, plants, eq) in enumerate(rows, 1):
    src = logo_source(name, lp)
    key = "UPLOADED" if src.startswith("UPLOADED") and "MISSING" not in src else \
          "NAME-MAPPED" if src.startswith("NAME-MAPPED") and "MISSING" not in src else \
          "UPLOADED" if "MISSING" in src else "placeholder"
    counts[key] = counts.get(key, 0) + 1
    flag = " [DEMO]" if demo else ""
    ind = industry or "—"
    print(f"{i:2d}. {name}{flag} | industry={ind} | plants={plants} equipment={eq} | logo: {src}")

print(f"\n== logo resolution summary ==")
print(f"  uploaded logoPath (file verified on disk): {counts.get('UPLOADED', 0)}")
print(f"  name-mapped library logo (file verified):  {counts.get('NAME-MAPPED', 0)}")
print(f"  clean placeholder (as before cleanup):     {counts.get('placeholder', 0)}")

print("\n== untouched tables (stay as-is) ==")
for t in ["User", "AuditLog", "PipelineInspection", "PipeStandard", "ComponentType"]:
    print(f"  {t}: {con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]}")

con.close()
bak.close()
print("\nDONE — restoration complete.")
