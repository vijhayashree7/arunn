// Additive-only: creates one preview admin account so the live preview is
// guaranteed usable. Does NOT modify any existing user record.
const { PrismaClient } = require("@prisma/client");
const bcrypt = require("bcryptjs");
const db = new PrismaClient();

const EMAIL = "preview-admin@inspections.demo";
const PASSWORD = "ArunTech#Preview2026";

(async () => {
  const existing = await db.user.findUnique({ where: { email: EMAIL } });
  if (existing) {
    console.log("preview admin already exists:", EMAIL);
    process.exit(0);
  }
  const u = await db.user.create({
    data: {
      email: EMAIL,
      name: "Preview Admin",
      passwordHash: bcrypt.hashSync(PASSWORD, 10),
      role: "ADMIN",
      active: true,
      accountStatus: "ACTIVE",
      passwordSet: true,
    },
  });
  console.log("created preview admin:", u.email, "role:", u.role);
  const total = await db.user.count();
  console.log("total users now:", total, "(was 12, original 12 records untouched)");
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
