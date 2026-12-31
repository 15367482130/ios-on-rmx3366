import struct, lzma, zlib, uuid, os
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
img = open(BASE + r'\work\loader-ufs15.img', 'rb').read()
orig = open(BASE + r'\baseline\ios-on-rmx3366-exp-v1\loader-logfix.img', 'rb').read()
dtb = open(BASE + r'\baseline\loader_dtb.bin', 'rb').read()
ksz = struct.unpack_from('<I', img, 8)[0]
body = img[2048:2048 + ksz]
assert body[-len(dtb):] == dtb
dec = zlib.decompress(body[:-len(dtb)], wbits=31)
oksz = struct.unpack_from('<I', orig, 8)[0]
odec = zlib.decompress(orig[2048:2048 + oksz], wbits=31)
assert dec[:0xb0] == odec[:0xb0] and dec[0x3000b0:] == odec[0x3000b0:]

outer = dec[0xb0:0x3000b0]
hlen = struct.unpack_from('<H', outer, 0x30)[0]
assert sum(struct.unpack_from('<%dH' % (hlen // 2), outer[:hlen])) & 0xffff == 0
p1 = hlen
f1sz = outer[p1 + 20] | outer[p1 + 21] << 8 | outer[p1 + 22] << 16
p2 = (p1 + f1sz + 7) & ~7
secp = p2 + 24
ssz = outer[secp] | outer[secp + 1] << 8 | outer[secp + 2] << 16
inner = lzma.decompress(outer[secp + 24:secp + ssz], format=lzma.FORMAT_ALONE)
fv = 8
extoff = struct.unpack_from('<H', inner, fv + 0x34)[0]
extsz = struct.unpack_from('<I', inner, fv + extoff + 16)[0]
p = (fv + extoff + extsz + 7) & ~7
pe = None
while inner[p:p + 16] != b'\xff' * 16:
    h = inner[p:p + 24]
    fs = h[20] | h[21] << 8 | h[22] << 16
    assert sum(h[i] for i in range(24) if i not in (17, 23)) & 0xff == 0
    q = (p + 24 + 3) & ~3
    end = p + fs
    while q + 4 <= end:
        ss = inner[q] | inner[q + 1] << 8 | inner[q + 2] << 16
        stp = inner[q + 3]
        if ss < 4 or q + ss > end:
            break
        if stp == 0x10 and uuid.UUID(bytes_le=h[:16]) == uuid.UUID('0D35CD8E-97EA-4F9A-96AF-0F0D89F76567'):
            pe = inner[q + 4:q + ss]
        q = (q + ss + 3) & ~3
    p = (p + fs + 7) & ~7
assert pe is not None
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
i1 = list(md.disasm(pe[0x8f28:0x8f30], 0x8f28))
print('0x8f28:', [(i.mnemonic, i.op_str) for i in i1])
assert i1[0].mnemonic == 'cmp' and i1[1].mnemonic == 'b.eq'
i2 = list(md.disasm(pe[0x8f48:0x8f4c], 0x8f48))[0]
assert i2.mnemonic == 'nop'
i3 = list(md.disasm(pe[0x2cb8:0x2cc0], 0x2cb8))[0]
assert i3.mnemonic == 'b'
print('loader-ufs15.img offline checks PASSED; XNUP identical to official')
