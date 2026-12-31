import io

base = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/xnu/files/bsd/dev/"

# ---- 1) hk_ufs.c: allocate the list area below 4 GB ----
p = base + "hk_ufs.c"
s = open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
old = ("\t\t\t\tif (kmem_alloc_contig(kernel_map, &area_va, round_page(0x11000), PAGE_MASK, 0, 0," + nl +
       "\t\t\t\t    KMA_KOBJECT | KMA_ZERO | KMA_DATA, VM_KERN_MEMORY_IOKIT) == KERN_SUCCESS) {")
new = ("\t\t\t\t/*" + nl +
       "\t\t\t\t * Keep the list below 4 GB: ABL's list and the loader's area are both there, and the" + nl +
       "\t\t\t\t * controller has never been asked to fetch a UTRD from higher memory on this phone." + nl +
       "\t\t\t\t * max_pnum is the highest physical page number cpm_allocate will hand out (page 0xfffff" + nl +
       "\t\t\t\t * is the last 4 KB of the low 4 GB)." + nl +
       "\t\t\t\t */" + nl +
       "\t\t\t\tif (kmem_alloc_contig(kernel_map, &area_va, round_page(0x11000), PAGE_MASK, 0xfffff, 0," + nl +
       "\t\t\t\t    KMA_KOBJECT | KMA_ZERO | KMA_DATA, VM_KERN_MEMORY_IOKIT) == KERN_SUCCESS) {")
assert old in s, "area alloc line not found"
s = s.replace(old, new, 1)
open(p, "w", encoding="utf-8", newline="").write(s)
print("hk_ufs.c: area alloc limited to <4GB")

# ---- 2) hk_ufshc.c: step-4 block: ring with no register access after it ----
p = base + "hk_ufshc.c"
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
new_block = [
    T * 5 + "if (hc_diag_step >= 4 && (hc_read(UFSHC_UTRLRSR) & 1)) {",
    T * 6 + "struct hc_slot *s0 = &hc_slots[SLOT_PROOF];",
    "",
    T * 6 + "/*",
    T * 6 + " * Ring slot 0 and touch no controller register afterwards: whether the reset",
    T * 6 + " * (seen when the doorbell was written in the earlier runs) is the doorbell",
    T * 6 + " * itself or the register reads that followed it is told apart by that alone.",
    T * 6 + " */",
    T * 6 + "FlushPoC_DcacheRegion((vm_offset_t)s0->utrd, 32);",
    T * 6 + "FlushPoC_DcacheRegion((vm_offset_t)s0->ucd, 2048);",
    T * 6 + 'hc_say("ufs: native: diag step %d: about to ring slot 0, utrd %08x %08x %08x %08x ucd %08x %08x %08x %08x\\n",',
    T * 6 + "    hc_diag_step, s0->utrd[0], s0->utrd[1], s0->utrd[2], s0->utrd[3],",
    T * 6 + "    s0->ucd[0], s0->ucd[1], s0->ucd[2], s0->ucd[3]);",
    T * 6 + "hc_write(UFSHC_UTRLDBR, 1u);",
    T * 6 + 'hc_say("ufs: native: diag step %d: rung slot 0, no register read after\\n", hc_diag_step);',
    T * 5 + "}",
]
lines[start:end + 1] = new_block
s = nl.join(lines)

# ---- 3) quiesce: skip the put-back when the diagnostic step was in use ----
old_q = ("\tif (!hc_usable) {" + nl + "\t\treturn;" + nl + "\t}" + nl +
         "\thc_closed = true;")
new_q = ("\tif (hc_diag_step >= 4) {" + nl +
         '\t\thc_say_late("ufs: native: diag step %d: quiesce skipped (doorbell and list left as they are)\\n",' + nl +
         "\t\t    hc_diag_step);" + nl +
         "\t\treturn;" + nl +
         "\t}" + nl +
         "\tif (!hc_usable) {" + nl + "\t\treturn;" + nl + "\t}" + nl +
         "\thc_closed = true;")
assert old_q in s, "quiesce anchor not found"
s = s.replace(old_q, new_q, 1)
open(p, "w", encoding="utf-8", newline="").write(s)
print("hk_ufshc.c: step-4 rings with no read after; quiesce skipped for diag step >= 4")
