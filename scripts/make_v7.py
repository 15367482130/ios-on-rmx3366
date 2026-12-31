import struct, uuid, lzma, zlib, os
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
SRC_EFI = os.path.join(BASE, 'work', 'dl_alioth_QcomPkg_Drivers_UFSDxe_UFSDxe.efi')
PATCH_EFI = os.path.join(BASE, 'work', 'UFSDxe_v7.efi')
DEPEX_BYTES = bytes.fromhex('02D0C7E5F439D2CB47AACD7F66EF76323808')
OUT_IMG = os.path.join(BASE, 'work', 'loader-ufs7.img')
OUT_RAW = os.path.join(BASE, 'work', 'raw-ufs7.bin')

md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)


def patch_ufs_pe():
    orig = open(SRC_EFI, 'rb').read()
    b = bytearray(orig)

    # Patch A: at 0x8f28..0x8f30 -> tbnz w20, #7, #0x8f00 ; nop
    # Encode TBNZ Wt, #7, offset (32-bit tbnz: base 0x37000000, b40 field at bits 23:19 = 7)
    imm14 = (0x8f00 - 0x8f28) >> 2
    assert (0x8f00 - 0x8f28) % 4 == 0 and -8192 <= imm14 < 8192
    tbnz = struct.pack('<I', 0x37000000 | ((7 & 0x1f) << 19) | ((imm14 & 0x3fff) << 5) | 20)
    b[0x8f28:0x8f30] = tbnz + struct.pack('<I', 0xd503201f)
    print('A @0x8f28:', [(i.mnemonic, i.op_str) for i in md.disasm(bytes(b[0x8f28:0x8f34]), 0x8f28)])

    # Patch B: at 0x2cb8 -> mov x0, xzr  (was mov x0, x26)
    movxz = struct.pack('<I', 0xaa1f03e0)
    b[0x2cb8:0x2cbc] = movxz
    print('B @0x2cb8:', [(i.mnemonic, i.op_str) for i in md.disasm(bytes(b[0x2cb4:0x2cc0]), 0x2cb4)])

    diffs = [i for i in range(len(b)) if b[i] != orig[i]]
    assert all((0x8f28 <= i < 0x8f30) or (0x2cb8 <= i < 0x2cbc) for i in diffs), [hex(i) for i in diffs]
    print('diff count:', len(diffs))
    open(PATCH_EFI, 'wb').write(b)
    return bytes(b)


def sum8(bb):
    return sum(bb) & 0xff


def align(x, a):
    return (x + a - 1) & ~(a - 1)


def mk_section(stype, payload):
    sz = 4 + len(payload)
    sec = bytes([sz & 0xFF, (sz >> 8) & 0xFF, (sz >> 16) & 0xFF, stype]) + payload
    return sec + b'\x00' * ((-len(sec)) & 3)


def mk_ffs_file(name_guid, ftype, attr, body, state=0xF8):
    name = uuid.UUID(name_guid).bytes_le
    total = 24 + len(body)
    hdr = bytearray(24)
    hdr[0:16] = name
    hdr[18] = ftype
    hdr[19] = attr
    hdr[20], hdr[21], hdr[22] = total & 0xFF, (total >> 8) & 0xFF, (total >> 16) & 0xFF
    hdr[23] = state
    hdr[17] = 0xAA
    hdr[16] = 0
    hdr[16] = (state + 0xAA - sum8(hdr)) & 0xFF
    return bytes(hdr) + body


def fv_fix_checksum(fv_bytearray):
    hlen = struct.unpack_from('<H', fv_bytearray, 0x30)[0]
    struct.pack_into('<H', fv_bytearray, 0x32, 0)
    words = struct.unpack_from('<%dH' % (hlen // 2), bytes(fv_bytearray[:hlen]))
    ck = (-sum(words)) & 0xFFFF
    struct.pack_into('<H', fv_bytearray, 0x32, ck)
    return ck


def main():
    ufs = patch_ufs_pe()
    raw = bytearray(open(os.path.join(BASE, 'baseline', 'loader_payload_raw.bin'), 'rb').read())
    dtb = open(os.path.join(BASE, 'baseline', 'loader_dtb.bin'), 'rb').read()
    OUTER_OFF = 0xB0
    OUTER_LEN = 0x300000
    outer = bytearray(raw[OUTER_OFF:OUTER_OFF + OUTER_LEN])

    hlen = struct.unpack_from('<H', outer, 0x30)[0]
    p1 = hlen
    f1sz = outer[p1 + 20] | outer[p1 + 21] << 8 | outer[p1 + 22] << 16
    p2 = align(p1 + f1sz, 8)
    secp = p2 + 24
    sec_sz = outer[secp] | outer[secp + 1] << 8 | outer[secp + 2] << 16
    stream = bytes(outer[secp + 24:secp + sec_sz])
    inner = bytearray(lzma.decompress(stream, format=lzma.FORMAT_ALONE))
    fv = 8
    fvlen = struct.unpack_from('<Q', inner, fv + 32)[0]
    extoff = struct.unpack_from('<H', inner, fv + 0x34)[0]
    extsz = struct.unpack_from('<I', inner, fv + extoff + 16)[0]

    p = align(fv + extoff + extsz, 8)
    last_end = p
    while p + 24 <= len(inner):
        if inner[p:p + 16] == b'\xff' * 16:
            break
        fs = inner[p + 20] | inner[p + 21] << 8 | inner[p + 22] << 16
        last_end = p + align(fs, 8)
        p = last_end
    assert p == last_end

    ui = mk_section(0x15, 'UFSDxe'.encode('utf-16le') + b'\x00\x00')
    dep = mk_section(0x13, DEPEX_BYTES)
    pe = mk_section(0x10, ufs)
    body = ui + dep + pe + b'\x00' * ((-len(ui + dep + pe)) & 3)
    ffs = mk_ffs_file('0D35CD8E-97EA-4F9A-96AF-0F0D89F76567', 0x07, 0x00, body)

    new_fv_len = align(fvlen + len(ffs) + 0x2000, 0x1000)
    new_inner = bytearray(inner[:last_end]) + ffs + b'\xff' * (8 + new_fv_len - last_end - len(ffs))
    assert len(new_inner) == 8 + new_fv_len
    struct.pack_into('<Q', new_inner, fv + 32, new_fv_len)
    nb, bl = struct.unpack_from('<II', new_inner, fv + 56)
    assert new_fv_len % bl == 0
    struct.pack_into('<I', new_inner, fv + 56, new_fv_len // bl)
    fv_fix_checksum(memoryview(new_inner)[fv:])

    filt = [{'id': lzma.FILTER_LZMA1, 'dict_size': 0x01000000, 'lc': 3, 'lp': 0, 'pb': 2, 'mode': lzma.MODE_NORMAL, 'nice_len': 128}]
    tmp = bytearray(lzma.compress(bytes(new_inner), format=lzma.FORMAT_ALONE, filters=filt))
    struct.pack_into('<Q', tmp, 5, len(new_inner))
    new_stream = bytes(tmp)
    assert lzma.decompress(new_stream, format=lzma.FORMAT_ALONE) == bytes(new_inner)

    new_sec_sz = 24 + len(new_stream)
    new_sec = bytes([new_sec_sz & 0xFF, (new_sec_sz >> 8) & 0xFF, (new_sec_sz >> 16) & 0xFF, 0x02])
    new_sec += bytes.fromhex('98584eee143959429d6edc7bd79403cf') + struct.pack('<HH', 0x18, 0x0001) + new_stream

    f2name = bytes(outer[p2:p2 + 16])
    f2 = bytearray(24)
    f2[0:16] = f2name
    f2[18], f2[19] = 0x0B, 0x00
    total2 = 24 + len(new_sec)
    f2[20], f2[21], f2[22], f2[23], f2[17] = total2 & 0xFF, (total2 >> 8) & 0xFF, (total2 >> 16) & 0xFF, 0xF8, 0xAA
    f2[16] = (0xF8 + 0xAA - sum8(f2)) & 0xFF
    newfile2 = bytes(f2) + new_sec
    assert p2 + total2 <= OUTER_LEN

    new_outer = bytearray(outer[:p2]) + newfile2 + b'\xff' * (OUTER_LEN - p2 - len(newfile2))
    assert sum(struct.unpack_from('<%dH' % (hlen // 2), bytes(new_outer[:hlen]))) & 0xFFFF == 0
    new_raw = bytearray(raw[:OUTER_OFF]) + new_outer + raw[OUTER_OFF + OUTER_LEN:]
    open(OUT_RAW, 'wb').write(new_raw)

    gz = zlib.compressobj(9, zlib.DEFLATED, 16 + zlib.MAX_WBITS)
    gzdata = gz.compress(bytes(new_raw)) + gz.flush()
    orig = open(os.path.join(BASE, 'baseline', 'ios-on-rmx3366-exp-v1', 'loader-logfix.img'), 'rb').read()
    hdr = bytearray(orig[:2048])
    kernel = gzdata + dtb
    struct.pack_into('<I', hdr, 8, len(kernel))
    out = hdr + kernel + b'\x00' * (align(2048 + len(kernel), 4096) - (2048 + len(kernel)))
    open(OUT_IMG, 'wb').write(out)
    print('wrote', OUT_IMG, len(out))


if __name__ == '__main__':
    main()
