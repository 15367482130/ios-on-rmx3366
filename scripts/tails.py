import os, struct

files = [
    r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\stock\boot.img",
    r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ofox\OFOX_OPPO_realme_SM8250_AC.img",
    r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1\loader-logfix.img",
    r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\loader-v2a.img",
]
for p in files:
    with open(p, "rb") as f:
        f.seek(-64, os.SEEK_END)
        tail = f.read(64)
    print(os.path.basename(p), len(open(p, "rb").read()))
    print("   tail hex:", tail.hex())
    print("   ascii:", "".join(chr(c) if 32 <= c < 127 else "." for c in tail))
    i = tail.find(b"AVBf")
    if i >= 0:
        ver, orig, vbo, vbs, res = struct.unpack_from(">IQQQI", tail, 0)
        print("   AVB footer: ver", ver, "orig_size", orig, "vbmeta_off", vbo, "vbmeta_size", vbs)
