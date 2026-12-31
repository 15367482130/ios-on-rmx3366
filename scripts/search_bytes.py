import sys, re

pats = [b"no partition information", b"block service is off", b"firmware table"]
files = [
    r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\loader_payload_raw.bin",
    r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\loader_logfix.efi",
    r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\raw-ufs4.bin",
    r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\loader-ufs4.img",
]
for f in files:
    try:
        d = open(f, "rb").read()
    except Exception as e:
        print("skip", f, e); continue
    for p in pats:
        i = d.find(p)
        if i >= 0:
            print(f.split("\\")[-1], hex(i), p)
