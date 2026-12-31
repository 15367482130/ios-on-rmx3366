import struct, lzma, zlib, uuid, hashlib
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
img = open(BASE + r'\work\loader-ufs6.img', 'rb').read()
orig_img = open(BASE + r'\baseline\ios-on-rmx3366-exp-v1\loader-logfix.img', 'rb').read()
dtb = open(BASE + r'\baseline\loader_dtb.bin', 'rb').read()

def align(x, a):
    return (x + a - 1) & ~(a - 1)

# 1. outer image header & gzip
ksz = struct.unpack_from('<I', img, 8)[0]
assert img[:8] == orig_img[:8]
assert ksz == struct.unpack_from('<I', img, 8)[0]
body = img[2048:2048 + ksz]
assert body[-len(dtb):] == dtb
gzpart = body[:-len(dtb)]
dec_raw = zlib.decompress(gzpart, wbits=16 + zlib.MAX_WBITS)
# check trailing unused data in gzip stream is zero/none
d = zlib.decompressobj(wbits=16 + zlib.MAX_WBITS)
d.decompress(gzpart)
assert len(d.unused_data) == 0 and d.eof
print('gzip roundtrip OK, raw len', hex(len(dec_raw)))

# 2. XNUP and loader.efi byte-identical to official loader-logfix
orig_raw = open(BASE + r'\baseline\loader_payload_raw.bin', 'rb').read()
assert len(dec_raw) == len(orig_raw)
# XNUP located in raw; find XNUP magic in both
x_off = orig_raw.find(b'XNUP')
assert x_off > 0 and dec_raw[x_off:x_off+4] == b'XNUP'
xsize = struct.unpack_from('<I', orig_raw, x_off + 4)[0] if x_off+8 < len(orig_raw) else 0
# compare region around loader.efi payload inside raw (everything outside outer FV 0xb0..0x3000b0)
assert dec_raw[:0xB0] == orig_raw[:0xB0]
assert dec_raw[0x3000B0:] == orig_raw[0x3000B0:]
print('raw outside outer FV (incl XNUP at %s) byte-identical to official loader-logfix: OK' % hex(x_off))

# 3. inner FV / FFS / PE checks
outer = dec_raw[0xB0:0x3000B0]
hlen = struct.unpack_from('<H', outer, 0x30)[0]
w = struct.unpack_from('<%dH' % (hlen // 2), outer[:hlen])
assert sum(w) & 0xFFFF == 0
p1 = hlen
f1sz = outer[p1 + 20] | outer[p1 + 21] << 8 | outer[p1 + 22] << 16
p2 = align(p1 + f1sz, 8)
secp = p2 + 24
sec_sz = outer[secp] | outer[secp + 1] << 8 | outer[secp + 2] << 16
stream = outer[secp + 24:secp + sec_sz]
usize_hdr = struct.unpack_from('<Q', stream, 5)[0]
inner = lzma.decompress(stream, format=lzma.FORMAT_ALONE)
assert len(inner) == usize_hdr
fv = 8
assert inner[fv + 0x28:fv + 0x2c] == b'_FVH'
fvlen = struct.unpack_from('<Q', inner, fv + 32)[0]
assert fv + fvlen == len(inner)
nb, bl = struct.unpack_from('<II', inner, fv + 56)
assert nb * bl == fvlen and fvlen % 4096 == 0
hlen2 = struct.unpack_from('<H', inner, fv + 0x30)[0]
words = struct.unpack_from('<%dH' % (hlen2 // 2), inner[fv:fv + hlen2])
assert sum(words) & 0xFFFF == 0, 'FV header checksum'

extoff = struct.unpack_from('<H', inner, fv + 0x34)[0]
extsz = struct.unpack_from('<I', inner, fv + extoff + 16)[0]
p = align(fv + extoff + extsz, 8)
guids = []
ufs_count = 0
partdxe_present = False
ufs_pe = None
while p + 24 <= len(inner):
    if inner[p:p+16] == b'\xff' * 16:
        break
    hdr = inner[p:p+24]
    fs = hdr[20] | hdr[21] << 8 | hdr[22] << 16
    ftype = hdr[18]
    state = hdr[23]
    # header checksum: sum of header bytes excluding state(23) and file cksum(17) == 0
    s = sum(hdr[i] for i in range(24) if i not in (17, 23)) & 0xff
    assert s == 0, ('FFS hdr cksum fail at', hex(p), s)
    # file checksum byte must be 0xAA since FFS_ATTRIB_CHECKSUM (0x40) not set
    if not (hdr[19] & 0x40):
        assert hdr[17] == 0xAA
    u = uuid.UUID(bytes_le=bytes(hdr[:16]))
    guids.append(u)
    # parse sections to find UI name and PE32
    q = align(p + 24, 4)
    end = p + fs
    pe_found = None
    ui_name = None
    dep_found = None
    while q + 4 <= end:
        ss = inner[q] | inner[q+1] << 8 | inner[q+2] << 16
        st = inner[q+3]
        if ss < 4 or q + ss > end:
            break
        payload = inner[q+4:q+ss]
        if st == 0x10: pe_found = payload
        elif st == 0x15:
            try: ui_name = payload.decode('utf-16le').rstrip('\x00')
            except Exception: pass
        elif st == 0x13: dep_found = payload
        q = align(q + ss, 4)
    if u == uuid.UUID('0D35CD8E-97EA-4F9A-96AF-0F0D89F76567'):
        ufs_count += 1
        ufs_pe = pe_found
        print('UFSDxe FFS at inner off', hex(p), 'size', fs, 'type', ftype, 'state', hex(state),
              'UI', ui_name, 'DEPEX', dep_found.hex() if dep_found else None)
        assert ftype == 0x07 and state == 0xf8 and ui_name == 'UFSDxe'
    if pe_found and pe_found[0:2] == b'MZ':
        # check if PartitionDxe by GUID or name later
        pass
    if ui_name and 'PartitionDxe' in ui_name:
        partdxe_present = True
    p = align(p + fs, 8)

print('total FFS files:', len(guids), 'unique GUIDs:', len(set(guids)))
assert len(guids) == len(set(guids)) and ufs_count == 1
assert partdxe_present, 'PartitionDxe not found by UI name'

# PE header of UFSDxe and patched instruction
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
ins = list(md.disasm(bytes(ufs_pe[0x8f28:0x8f38]), 0x8f28))
print('UFS PE @0x8f28:', [(hex(i.address), i.mnemonic, i.op_str) for i in ins])
assert ins[1].mnemonic == 'b.eq' and int(ins[1].op_str.lstrip('#'), 16) == 0x8f00
machine = struct.unpack_from('<H', ufs_pe, struct.unpack_from('<I', ufs_pe, 0x3c)[0] + 4)[0]
assert machine == 0xaa64
print('ALL OFFLINE VERIFICATIONS PASSED for loader-ufs6.img, sha256=', hashlib.sha256(img).hexdigest())
