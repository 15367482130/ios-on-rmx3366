import struct

INNER = r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\inner_fv_ufs4.bin"
inner = open(INNER, "rb").read()

fv = 8
extoff = struct.unpack_from("<H", inner, fv + 0x34)[0]
extsz = struct.unpack_from("<I", inner, fv + extoff + 16)[0]
p = (fv + extoff + extsz + 7) & ~7

files = []
while p + 24 <= len(inner):
    if inner[p:p + 16] == b"\xff" * 16:
        break
    ftype = inner[p + 18]
    fs = inner[p + 20] | inner[p + 21] << 8 | inner[p + 22] << 16
    q = p + 24
    end = p + fs
    ui = ""
    depex = None
    while q + 4 <= end:
        sz = inner[q] | inner[q + 1] << 8 | inner[q + 2] << 16
        st = inner[q + 3]
        hdr = 4
        if sz == 0xFFFFFF:
            sz = struct.unpack_from("<I", inner, q + 4)[0]
            hdr = 8
        if sz < hdr or q + sz > end:
            break
        if st == 0x15:
            ui = inner[q + hdr:q + sz].decode("utf-16le", "ignore").strip("\x00")
        if st == 0x13:
            depex = inner[q + hdr:q + sz]
        q += (sz + 3) & ~3
    files.append(dict(i=len(files), name=ui, type=ftype, off=p, size=fs, depex=depex))
    p += (fs + 7) & ~7

print("files", len(files))
g2 = bytes.fromhex("fa5f306bf47d4ac4a47d882f8204ec30")
g1 = bytes.fromhex("d0c7e5f4d23947cbaacd7f66ef763238")  # gEfiSMEMProtocolGuid guess from depex bytes

for f in files:
    body = inner[f["off"]:f["off"] + f["size"]]
    n2 = body.count(g2)
    n1 = body.count(g1)
    if n2 or n1:
        print("HIT", f["i"], f["name"], "type", f["type"], "size", hex(f["size"]), "g2x", n2, "g1x", n1,
              "depexLen", None if f["depex"] is None else len(f["depex"]))

print("---- UFSDxe file ----")
for f in files:
    if "ufs" in f["name"].lower():
        print(f["i"], f["name"], "type", f["type"], "off", hex(f["off"]), "size", hex(f["size"]))
        if f["depex"] is not None:
            print("  depex", f["depex"].hex())

print("---- all names ----")
print(", ".join("%d:%s" % (f["i"], f["name"] or "?") for f in files))