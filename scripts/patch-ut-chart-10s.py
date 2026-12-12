# Patch vessel-ut-reference.ts for the UT Thickness Measurement request:
#   1. Add the "SCH 10S" wall column to the H (carbon steel) chart rows,
#      values taken from the ASME B36.10/B36.19 wall-thickness table
#      (identical to the B36.19M 10S column the V chart already carries).
#      NPS 26-48 have NO 10S entry in the chart — intentionally omitted.
#   2. Replace "SCH 10" with "SCH 10S" in the offered H schedule set
#      (the user's highlighted list: 10S 20 30 40 STD 60 XS 80 100 120
#      140 160 XXS — bare "10" is NOT in the highlighted set; its data
#      stays in the chart so legacy saved rows still resolve a WT).
#   3. vutmHSchedulesFor returns BARE display labels (no "SCH " prefix),
#      matching the request ("Do not add SCH before the schedule values").
import re

P = 'src/lib/vessel-ut-reference.ts'
src = open(P).read()

TEN_S = {
    '"1/4"': '1.65', '"1/2"': '2.11', '"3/4"': '2.11', '"1"': '2.77',
    '"1 1/4"': '2.77', '"1 1/2"': '2.77', '"2"': '2.77', '"2 1/2"': '3.05',
    '"3"': '3.05', '"3 1/2"': '3.05', '"4"': '3.05', '"5"': '3.4',
    '"6"': '3.4', '"8"': '3.76', '"10"': '4.19', '"12"': '4.57',
    '"14"': '4.78', '"16"': '4.78', '"18"': '4.78', '"20"': '5.54',
    '"22"': '5.54', '"24"': '6.35',
}

lines = src.split('\n')
out = []
inserted = 0
for line in lines:
    m = re.match(r'\s*H\(("(?:[^"]|\\")+"),', line)
    if m and m.group(1) in TEN_S and '"SCH 10S"' not in line:
        wt = TEN_S[m.group(1)]
        idx = line.index('{')
        line = line[:idx + 1] + f' "SCH 10S": "{wt}",' + line[idx + 1:]
        inserted += 1
    out.append(line)
assert inserted == 22, f'expected 22 insertions, got {inserted}'
src = '\n'.join(out)

# VUTM_H_SCHEDULES: highlighted set — SCH 10 out, SCH 10S in (order per request)
old_const = '''export const VUTM_H_SCHEDULES = [
  "SCH 10",
  "SCH 20",
  "SCH 30",
  "SCH STD",'''
new_const = '''export const VUTM_H_SCHEDULES = [
  // Highlighted schedule set from the uploaded ANSI B36.10/B36.19 chart,
  // in the requested display order (bare labels — no "SCH " prefix in the
  // dropdown). "SCH 10" is not in the highlighted set; its values remain
  // in the chart data above so legacy saved rows still resolve a WT.
  "SCH 10S",
  "SCH 20",
  "SCH 30",
  "SCH 40",
  "SCH STD",'''
assert old_const in src, 'VUTM_H_SCHEDULES head not found'
src = src.replace(old_const, new_const, 1)

# vutmHSchedulesFor: bare display labels
old_fn = '''export function vutmHSchedulesFor(nps: string): string[] {
  const size = vutmHSize(nps);
  if (!size) return [];
  return VUTM_H_SCHEDULES.filter((s) => size.schedules[s] !== undefined);
}'''
new_fn = '''export function vutmHSchedulesFor(nps: string): string[] {
  const size = vutmHSize(nps);
  if (!size) return [];
  return VUTM_H_SCHEDULES.filter((s) => size.schedules[s] !== undefined).map(
    vutmScheduleShort,
  );
}'''
assert old_fn in src, 'vutmHSchedulesFor not found'
src = src.replace(old_fn, new_fn, 1)

open(P, 'w').write(src)
print('OK: 10S inserted into', inserted, 'H rows; constant + bare labels updated')
