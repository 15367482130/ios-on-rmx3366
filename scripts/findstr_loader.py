import re, sys

path = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\loader-ufs4.img"
d = open(path, "rb").read()
ss = [m.group().decode("ascii", "ignore") for m in re.finditer(rb"[\x20-\x7e]{8,}", d)]
seen = set()
for s in ss:
    low = s.lower()
    if ("ufs" in low or "partition" in low) and s not in seen:
        seen.add(s)
        print(repr(s[:220]))