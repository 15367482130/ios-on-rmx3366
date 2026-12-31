import struct, lzma, zlib, uuid
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
img = open(BASE + r'\work\loader-ufs8.img', 'rb').read()
orig = open(BASE + r'\baseline\ios-on-rmx3366-exp-v1\loader-logfix.img', 'rb').read()
dtb = open(BASE + r'\baseline\loader_dtb.bin', 'rb').read()
ksz = struct.unpack_from('<I', img, 8)[0]
body = img[2048:2048 + ksz]
assert body[-len(dtb):] == dtb
dec = zlib.decompress(body[:-len(dtb)], wbits=31)
oksz = struct.unpack_from('<I', orig, 8)[0]
odec = zlib.decompress(orig[2048:2048 + oksz], wbits=31)
assert dec[:0xb0] == odec[:0xb0] and dec[0x3000b0:] == odec[0x3000b0:]
print('XNUP / loader.efi byte-identical to official: OK')

outer = dec[0xb0:0x3000b0]
hlen = struct.unpack_from('<H', outer, 0x30)[0]
assert sum(struct.unpack_from('<%dH' % (hlen // 2), outer[:hlen])) & 0xffff == 0
p1 = hlen
f1sz = outer[p1 + 20] | outer[p1 + 21] << 8 | outer[p1 + 22] << 16
p2 = (p1 + f1sz + 7) & ~7
secp = p2 + 24
ssz = outer[secp] | outer[secp + 1] << 8 | outer[secp + 2] << 16
st = outer[secp + 24:secp + ssz]
inner = lzma.decompress(st, format=lzma.FORMAT_ALONE)
assert len(inner) == struct.unpack_from('<Q', st, 5)[0]
fv = 8
fvlen = struct.unpack_from('<Q', inner, fv + 32)[0]
nb, bl = struct.unpack_from('<II', inner, fv + 56)
assert nb * bl == fvlen and fv + fvlen == len(inner)
hl2 = struct.unpack_from('<H', inner, fv + 0x30)[0]
assert sum(struct.unpack_from('<%dH' % (hl2 // 2), inner[fv:fv + hl2])) & 0xffff == 0

extoff = struct.unpack_from('<H', inner, fv + 0x34)[0]
extsz = struct.unpack_from('<I', inner, fv + extoff + 16)[0]
p = (fv + extoff + extsz + 7) & ~7
guids = []
found = False
partdxe = False
while p + 24 <= len(inner):
    if inner[p:p + 16] == b'\xff' * 16:
        break
    h = inner[p:p + 24]
    fs = h[20] | h[21] << 8 | h[22] << 16
    assert sum(h[i] for i in range(24) if i not in (17, 23)) & 0xff == 0
    u = uuid.UUID(bytes_le=h[:16])
    guids.append(u)
    q = (p + 24 + 3) & ~3
    end = p + fs
    while q + 4 <= end:
        ss = inner[q] | inner[q + 1] << 8 | inner[q + 2] << 16
        stp = inner[q + 3]
        if ss < 4 or q + ss > end:
            break
        if stp == 0x15:
            name = inner[q + 4:q + ss].decode('utf-16le', 'ignore').rstrip('\x00')
            if 'PartitionDxe' in name:
                partdxe = True
        if u == uuid.UUID('0D35CD8E-97EA-4F9A-96AF-0F0D89F76567'):
            found = True
            if stp == 0x10:
                pe = inner[q + 4:q + ss]
                md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
                print('UFS @0x8f24:', [(hex(i.address), i.mnemonic, i.op_str) for i in md.disasm(pe[0x8f24:0x8f38], 0x8f24)])
                print('UFS @0x2cb4:', [(hex(i.address), i.mnemonic, i.op_str) for i in md.disasm(pe[0x2cb4:0x2cc0], 0x2cb4)])
        q = (q + ss + 3) & ~3
    p = (p + fs + 7) & ~7

assert found and partdxe and len(guids) == len(set(guids))
print('ALL OFFLINE CHECKS PASSED for loader-ufs8.img; FFS count =', len(guids))
