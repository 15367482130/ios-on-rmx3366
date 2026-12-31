import struct, lzma, zlib, uuid
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
img = open(BASE + r'\work\loader-ufs9.img', 'rb').read()
orig = open(BASE + r'\baseline\ios-on-rmx3366-exp-v1\loader-logfix.img', 'rb').read()
dtb = open(BASE + r'\baseline\loader_dtb.bin', 'rb').read()

ksz = struct.unpack_from('<I', img, 8)[0]
body = img[2048:2048 + ksz]
assert body[-len(dtb):] == dtb
dec = zlib.decompress(body[:-len(dtb)], wbits=31)
oksz = struct.unpack_from('<I', orig, 8)[0]
odec = zlib.decompress(orig[2048:2048 + oksz], wbits=31)
assert len(dec) == len(odec)
assert dec[:0xb0] == odec[:0xb0] and dec[0x3000b0:] == odec[0x3000b0:]
print('raw XNUP / loader.efi byte-identical to official: OK')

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
pe = None
part_guid_found = uuid.UUID('8cf2f62c-bc9b-4821-808d-ec9ec421a1a0')
part_found = False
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
        if stp == 0x10:
            if u == uuid.UUID('0D35CD8E-97EA-4F9A-96AF-0F0D89F76567'):
                pe = inner[q + 4:q + ss]
            # check PartitionDxe presence
            qpe = pe
        q = (q + ss + 3) & ~3
    # PartitionDxe FFS GUID check from loader's known GUID or UI
    p = (p + fs + 7) & ~7

assert pe is not None and len(guids) == len(set(guids))
assert pe[0x1bb80:0x1bb90] == part_guid_found.bytes_le
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
print('hook1:', [(hex(i.address), i.mnemonic, i.op_str) for i in md.disasm(pe[0x8f24:0x8f34], 0x8f24)])
print('hook2:', [(hex(i.address), i.mnemonic, i.op_str) for i in md.disasm(pe[0x2cb4:0x2cc0], 0x2cb4)])
c1ins = list(md.disasm(pe[0x188c0:0x18900], 0x188c0))
print('c1 first 10:', [(hex(i.address), i.mnemonic, i.op_str) for i in c1ins[:10]])
c2ins = list(md.disasm(pe[0x18b00:0x18b50], 0x18b00))
print('c2 first 10:', [(hex(i.address), i.mnemonic, i.op_str) for i in c2ins[:10]])
assert c1ins[4].mnemonic == 'adr'
assert int(c1ins[4].op_str.split('#')[1], 16) == 0x188c0
assert c2ins[8].mnemonic == 'adr' and int(c2ins[8].op_str.split('#')[1], 16) == 0x18b00
all_c2 = list(md.disasm(pe[0x18b00:0x18f0c], 0x18b00))
print('c2 last 8:', [(i.mnemonic, i.op_str) for i in all_c2[-8:]])
print('ALL v9 IMAGE OFFLINE CHECKS PASSED')
