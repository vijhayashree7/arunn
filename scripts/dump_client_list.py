#!/usr/bin/env python3
"""Dump the restored client list with logo verification to download/ as CSV."""
import sqlite3, csv, re, os

DB = "/home/z/my-project/db/custom.db"
LOGO_DIR = "/home/z/my-project/storage/logos/clients"
OUT = "/home/z/my-project/download/restored-client-list-verified.csv"

MAPPING_KEYS = {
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

def normalize(name):
    if not name:
        return ""
    s = re.sub(r"\s+", " ", name.lower().strip())
    s = re.sub(r"[&/\\,.()'\"!\-;:]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()

con = sqlite3.connect(DB)
rows = con.execute(
    "SELECT name, industry, contactName, contactEmail, contactPhone, address, isDemo, logoPath, "
    "(SELECT COUNT(*) FROM Plant p WHERE p.clientId = Client.id), "
    "(SELECT COUNT(*) FROM Equipment e JOIN Plant p ON e.plantId = p.id WHERE p.clientId = Client.id) "
    "FROM Client ORDER BY name COLLATE NOCASE").fetchall()

with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["#", "Client name", "Industry", "Contact", "Email", "Phone", "Plants", "Equipment",
                "Logo source", "Logo file", "Verified"])
    up = mp = ph = 0
    for i, (name, ind, cn, ce, cp, addr, demo, lp, plants, eq) in enumerate(rows, 1):
        suffix = " [DEMO]" if demo else ""
        if lp and os.path.exists(lp):
            src, fname, ok = "uploaded logoPath", os.path.basename(lp), "YES"
            up += 1
        else:
            m = MAPPING_KEYS.get(normalize(name))
            if m and os.path.exists(os.path.join(LOGO_DIR, m)):
                src, fname, ok = "name-mapped library", m, "YES"
                mp += 1
            else:
                src, fname, ok = "placeholder (none existed pre-cleanup)", "-", "n/a"
                ph += 1
        w.writerow([i, name + suffix, ind or "-", cn or "-", ce or "-", cp or "-", plants, eq, src, fname, ok])

print(f"wrote {OUT}")
print(f"uploaded={up}  name-mapped={mp}  placeholder={ph}  total={len(rows)}")
assert len(rows) == 61 and up == 4 and mp == 53 and ph == 4, "unexpected counts!"
print("counts match pre-cleanup state: 61 clients, 57 logos verified, 4 placeholders")
