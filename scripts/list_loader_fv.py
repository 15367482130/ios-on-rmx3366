import struct, uuid, lzma, sys

RAW = r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\raw-ufs4.bin"
d = open(RAW, "rb").read()
OUTER_OFF = 0xB0
OUTER_LEN = 0x300000
outer = d[OUTER_OFF:OUTER_OFF + OUTER_LEN]
hlen = struct.unpack_from("<H", outer, 0x30)[0]
p1 = hlen
f1sz = outer[p1 + 20] | outer[p1 + 21] << 8 | outer[p1 + 22] << 16
p2 = (p1 + f1sz + 7) & ~7
secp = p2 + 24
sec_sz = outer[secp] | outer[secp + 1] << 8 | outer[secp + 2] << 16
stream = bytes(outer[secp + 24:secp + sec_sz])
inner = lzma.decompress(stream, format=lzma.FORMAT_ALONE)
print("inner len", hex(len(inner)))
fv = 8
fvlen = struct.unpack_from("<Q", inner, fv + 32)[0]
hlen2 = struct.unpack_from("<H", inner, fv + 0x30)[0]
extoff = struct.unpack_from("<H", inner, fv + 0x34)[0]
extsz = struct.unpack_from("<I", inner, fv + extoff + 16)[0]
p = (fv + extoff + extsz + 7) & ~7
cnt = 0
names = []
while p + 24 <= len(inner):
    if inner[p:p + 16] == b"\xff" * 16:
        break
    fs = inner[p + 20] | inner[p + 21] << 8 | inner[p + 22] << 16
    # walk sections for UI name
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
    names.append((ui, fs))
    cnt += 1
    p += (fs + 7) & ~7
print("files:", cnt)
for i, (n, fs) in enumerate(names):
    print(i, repr(n), hex(fs))