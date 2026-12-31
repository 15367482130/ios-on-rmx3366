import io, sys

p = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/xnu/files/bsd/dev/hk_ufshc.c"
s = open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
lines = s.split(nl)

start = None
for i, l in enumerate(lines):
    if "if (hc_diag_step >= 4 && (hc_read(UFSHC_UTRLRSR) & 1)) {" in l:
        start = i
        break
assert start is not None, "step-4 block not found"
end = None
for j in range(start + 1, start + 40):
    if lines[j].strip() == "}":
        end = j
        break
assert end is not None, "closing brace not found"

T = "\t"
new = [
    T * 5 + "if (hc_diag_step >= 4 && (hc_read(UFSHC_UTRLRSR) & 1)) {",
    T * 6 + "struct hc_slot *s0 = &hc_slots[SLOT_PROOF];",
    "",
    T * 6 + "/* No mapping here: this runs with interrupts off, and ml_io_map_unmappable",
    T * 6 + " * allocates (zalloc asserts from an interrupt-disabled context).  Just flush",
    T * 6 + " * the cached descriptors and ring slot 0, then return without waiting. */",
    T * 6 + "FlushPoC_DcacheRegion((vm_offset_t)s0->utrd, 32);",
    T * 6 + "FlushPoC_DcacheRegion((vm_offset_t)s0->ucd, 2048);",
    T * 6 + 'hc_say("ufs: native: diag step %d: utrd %08x %08x %08x %08x ucd %08x %08x %08x %08x\\n",',
    T * 6 + "    hc_diag_step, s0->utrd[0], s0->utrd[1], s0->utrd[2], s0->utrd[3],",
    T * 6 + "    s0->ucd[0], s0->ucd[1], s0->ucd[2], s0->ucd[3]);",
    T * 6 + "hc_write(UFSHC_UTRLDBR, 1u);",
    T * 6 + 'hc_say("ufs: native: diag step %d: rung slot 0 dbr=%08x is=%08x hcs=%08x (returning now; no "',
    T * 6 + '    "wait)\\n", hc_diag_step, hc_read(UFSHC_UTRLDBR), hc_read(UFSHC_IS), hc_read(UFSHC_HCS));',
    T * 5 + "}",
]
lines[start:end + 1] = new
open(p, "w", encoding="utf-8", newline="").write(nl.join(lines))
print("replaced lines", start + 1, "to", end + 1, "with", len(new), "lines")
