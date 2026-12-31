import re, glob, os

base = r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\gz"
raw = []
for f in sorted(glob.glob(base + r"\rawprogram*.xml")):
    t = open(f, encoding="utf-8", errors="ignore").read()
    for m in re.finditer(r"<program\b[^>]*>", t):
        tag = m.group()
        d = dict(re.findall(r'(\w+)="([^"]*)"', tag))
        if "label" in d:
            raw.append((d.get("start_sector"), d.get("num_partition_sectors"), d["label"], os.path.basename(f)))
for s, n, l, f in raw:
    if any(k in l for k in ("userdata", "super", "boot", "recovery", "rawdump", "cache", "metadata")):
        print(f"{l:16s} start={s!r:28s} num={n!r:24s} {f}")
nums = [(int(s) // 8, int(n) // 8, l) for s, n, l, f in raw if s.isdigit() and n.isdigit()]
nums.sort()
print("max numeric end LBA4k", max(s + n for s, n, l in nums))
for s, n, l in nums:
    if not (s + n <= 25374720 or s > 30617594):
        print("target overlap:", l, s, s + n - 1)