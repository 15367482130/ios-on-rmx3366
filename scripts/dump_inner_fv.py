import struct, lzma, re, uuid

RAW = r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\raw-ufs4.bin"
OUT = r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\inner_fv_ufs4.bin"
d = open(RAW, "rb").read()
outer = d[0xB0:0xB0 + 0x300000]
hlen = struct.unpack_from("<H", outer, 0x30)[0]
p1 = hlen
f1sz = outer[p1 + 20] | outer[p1 + 21] << 8 | outer[p1 + 22] << 16
p2 = (p1 + f1sz + 7) & ~7
secp = p2 + 24
sec_sz = outer[secp] | outer[secp + 1] << 8 | outer[secp + 2] << 16
stream = bytes(outer[secp + 24:secp + sec_sz])
inner = lzma.decompress(stream, format=lzma.FORMAT_ALONE)
open(OUT, "wb").write(inner)
print("inner len", hex(len(inner)), len(inner))

# search
for k in (b"phy_init", b"PHY_Speed", b"M-PHY", b"Bus Speed", b"phy_init_success"):
    i = inner.find(k)
    print(k, hex(i) if i >= 0 else -1)

# enumerate files and print index,name,offset,size
fv = 8
hlen2 = struct.unpack_from("<H", inner, fv + 0x30)[0]
extoff = struct.unpack_from("<H", inner, fv + 0x34)[0]
extsz = struct.unpack_from("<I", inner, fv + extoff + 16)[0]
p = (fv + extoff + extsz + 7) & ~7
files = []
while p + 24 <= len(inner):
    if inner[p:p + 16] == b"\xff" * 16:
        break
    fs = inner[p + 20] | inner[p + 21] << 8 | inner[p + 22] << 16
    q = p + 24
    end = p + fs
    ui = ""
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
            break
        q += (sz + 3) & ~3
    files.append((len(files), ui, p, fs))
    p += (fs + 7) & ~7

print("files", len(files))
for i, n, off, fs in files:
    if any(s in n.lower() for s in ("ufs", "part", "disk", "fat", "block")):
        print(i, repr(n), hex(off), hex(fs))

# dump partition dxe and search guid
for i, n, off, fs in files:
    body = inner[off:off + fs]
    if b"PartitionInfo" in body or bytes.fromhex("2cf6f28c9bbc2148808dec9ec421a1a0") in body:
        print("PART-INFO-ref in file", i, n, hex(off), hex(fs))
# dump ufs file content
for i, n, off, fs in files:
    if "ufs" in n.lower():
        open(r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\ufs_in_fv.bin", "wb").write(inner[off:off + fs])
        print("saved ufs file", i, n, len(inner[off:off + fs]))