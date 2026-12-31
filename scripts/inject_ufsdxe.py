import struct, uuid, lzma, zlib, sys, os

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
RAW = os.path.join(BASE, 'baseline', 'loader_payload_raw.bin')
DTB = os.path.join(BASE, 'baseline', 'loader_dtb.bin')
UFS = os.path.join(BASE, 'work', 'UFSDxe_kebab.efi')
OUT_IMG = os.path.join(BASE, 'work', 'loader-ufs.img')
OUT_RAW = os.path.join(BASE, 'work', 'raw-ufs.bin')

def sum8(b):
    return sum(b) & 0xff

def align(x, a):
    return (x + a - 1) & ~(a - 1)

def mk_section(stype, payload):
    sz = 4 + len(payload)
    assert sz < 0xFFFFFF
    sec = bytes([sz & 0xFF, (sz >> 8) & 0xFF, (sz >> 16) & 0xFF, stype]) + payload
    pad = (-len(sec)) & 3
    return sec + b'\x00' * pad

def mk_ffs_file(name_guid, ftype, attr, body, state=0xF8):
    name = uuid.UUID(name_guid).bytes_le
    total = 24 + len(body)
    assert total <= 0xFFFFFF
    hdr = bytearray(24)
    hdr[0:16] = name
    hdr[18] = ftype
    hdr[19] = attr
    hdr[20] = total & 0xFF
    hdr[21] = (total >> 8) & 0xFF
    hdr[22] = (total >> 16) & 0xFF
    hdr[23] = state
    # data checksum byte (offset 17) must be 0xAA when attr & 0x40 == 0
    hdr[17] = 0xAA
    hdr[16] = 0
    # header checksum byte (offset 16): sum8(header) - state - 0xAA == 0 mod 256
    hdr[16] = (state + 0xAA - sum8(hdr)) & 0xFF
    assert (sum8(hdr) - state - hdr[17]) & 0xFF == 0
    return bytes(hdr) + body

def fv_fix_checksum(fv_bytearray):
    # fv header: HeaderLength at 0x30, checksum at 0x32
    hlen = struct.unpack_from('<H', fv_bytearray, 0x30)[0]
    struct.pack_into('<H', fv_bytearray, 0x32, 0)
    words = struct.unpack_from('<%dH' % (hlen // 2), bytes(fv_bytearray[:hlen]))
    s = sum(words) & 0xFFFF
    ck = (-s) & 0xFFFF
    struct.pack_into('<H', fv_bytearray, 0x32, ck)
    words = struct.unpack_from('<%dH' % (hlen // 2), bytes(fv_bytearray[:hlen]))
    assert (sum(words) & 0xFFFF) == 0
    return ck

def main():
    raw = bytearray(open(RAW, 'rb').read())
    dtb = open(DTB, 'rb').read()
    ufs = open(UFS, 'rb').read()
    assert raw[0x28:0x2c] != b'' and raw[0xb0 + 0x28:0xb0 + 0x2c] == b'_FVH'
    OUTER_OFF = 0xB0
    OUTER_LEN = 0x300000
    outer = bytearray(raw[OUTER_OFF:OUTER_OFF + OUTER_LEN])

    # --- locate outer FV file2 (the LZMA'd inner FV image file)
    hlen = struct.unpack_from('<H', outer, 0x30)[0]
    p1 = hlen
    f1sz = outer[p1 + 20] | outer[p1 + 21] << 8 | outer[p1 + 22] << 16
    p2 = align(p1 + f1sz, 8)
    f2sz = outer[p2 + 20] | outer[p2 + 21] << 8 | outer[p2 + 22] << 16
    print('outer file1 @%x sz=%x  file2 @%x sz=%x' % (p1, f1sz, p2, f2sz))

    # --- decompress inner FV (LZMA GUIDED)
    secp = p2 + 24
    assert outer[secp + 3] == 0x02
    sec_sz = outer[secp] | outer[secp + 1] << 8 | outer[secp + 2] << 16
    doff = struct.unpack_from('<H', outer, secp + 20)[0]
    assert doff == 0x18, hex(doff)
    stream = bytes(outer[secp + 24:secp + sec_sz])
    inner = bytearray(lzma.decompress(stream, format=lzma.FORMAT_ALONE))
    print('inner len', hex(len(inner)), 'prefix', inner[:8].hex())
    fv = 8
    assert inner[fv + 0x28:fv + 0x2c] == b'_FVH'
    fvlen = struct.unpack_from('<Q', inner, fv + 32)[0]
    hlen2 = struct.unpack_from('<H', inner, fv + 0x30)[0]
    extoff = struct.unpack_from('<H', inner, fv + 0x34)[0]
    extsz = struct.unpack_from('<I', inner, fv + extoff + 16)[0]
    print('inner FV len', hex(fvlen), 'actual', hex(len(inner) - fv), 'hlen', hex(hlen2), 'ext', hex(extoff), hex(extsz))
    assert len(inner) == fv + fvlen

    # --- walk files to find free space / end
    p = align(fv + extoff + extsz, 8)
    last_end = p
    while p + 24 <= len(inner):
        if inner[p:p + 16] == b'\xff' * 16:
            break
        fs = inner[p + 20] | inner[p + 21] << 8 | inner[p + 22] << 16
        assert fs >= 24
        last_end = p + align(fs, 8)
        p = last_end
    print('files end at', hex(last_end), 'first free', hex(p), 'fv end', hex(fv + fvlen))
    # free space should start at last_end (p) and remaining must be 0xFF
    assert p == last_end

    # --- build UFSDxe FFS file
    ui = mk_section(0x15, 'UFSDxe'.encode('utf-16le') + b'\x00\x00')
    dep = mk_section(0x13, b'\x06\x08')  # TRUE; END
    pe = mk_section(0x10, ufs)
    body = ui + dep + pe
    body = body + b'\x00' * ((-len(body)) & 3)
    ffs = mk_ffs_file('0D35CD8E-97EA-4F9A-96AF-0F0D89F76567', 0x07, 0x00, body)
    print('UFSDxe FFS file size', len(ffs), hex(len(ffs)))
    assert len(ffs) % 4 == 0

    # --- grow inner FV
    new_fv_len = align(fvlen + len(ffs) + 0x2000, 0x1000)  # add file + slack, page aligned
    delta = new_fv_len - fvlen
    new_inner = bytearray(inner[:last_end])
    new_inner += ffs
    new_inner += b'\xff' * (8 + new_fv_len - len(new_inner))  # pad to new fv end
    assert len(new_inner) == 8 + new_fv_len
    # patch FvLength & blockmap numblocks
    struct.pack_into('<Q', new_inner, fv + 32, new_fv_len)
    nb, bl = struct.unpack_from('<II', new_inner, fv + 56)
    assert nb * bl == fvlen, (nb, bl, fvlen)
    assert new_fv_len % bl == 0
    struct.pack_into('<I', new_inner, fv + 56, new_fv_len // bl)
    ck = fv_fix_checksum(memoryview(new_inner)[fv:])
    print('new inner FV len', hex(new_fv_len), 'delta', hex(delta), 'hdr cksum', hex(ck))

    # --- recompress LZMA
    filt = [{'id': lzma.FILTER_LZMA1, 'dict_size': 0x01000000, 'lc': 3, 'lp': 0, 'pb': 2, 'mode': lzma.MODE_NORMAL, 'nice_len': 128}]
    new_stream = lzma.compress(bytes(new_inner), format=lzma.FORMAT_ALONE, filters=filt)
    print('lzma stream old', len(stream), 'new', len(new_stream))
    assert new_stream[0] == 0x5D
    # roundtrip
    assert lzma.decompress(new_stream, format=lzma.FORMAT_ALONE) == bytes(new_inner)

    # --- rebuild outer file2
    new_sec_sz = 24 + len(new_stream)
    assert new_sec_sz < 0xFFFFFF
    new_sec = bytes([new_sec_sz & 0xFF, (new_sec_sz >> 8) & 0xFF, (new_sec_sz >> 16) & 0xFF, 0x02])
    new_sec += bytes.fromhex('98584eee143959429d6edc7bd79403cf')  # LZMA GUID
    new_sec += struct.pack('<HH', 0x18, 0x0001)
    new_sec += new_stream
    assert len(new_sec) == new_sec_sz

    f2name = bytes(outer[p2:p2 + 16])
    f2 = bytearray(24)
    f2[0:16] = f2name
    f2[18] = 0x0B  # FV_IMAGE
    f2[19] = 0x00
    total2 = 24 + len(new_sec)
    assert total2 < 0xFFFFFF
    f2[20] = total2 & 0xFF
    f2[21] = (total2 >> 8) & 0xFF
    f2[22] = (total2 >> 16) & 0xFF
    f2[23] = 0xF8
    f2[17] = 0xAA
    f2[16] = 0
    f2[16] = (0xF8 + 0xAA - sum8(f2)) & 0xFF
    assert (sum8(f2) - 0xF8 - 0xAA) & 0xFF == 0
    newfile2 = bytes(f2) + new_sec
    assert p2 + total2 <= OUTER_LEN, (hex(p2 + total2), hex(OUTER_LEN))

    new_outer = bytearray(outer[:p2])
    new_outer += newfile2
    new_outer += b'\xff' * (OUTER_LEN - len(new_outer))
    assert len(new_outer) == OUTER_LEN
    # verify outer FV hdr checksum still valid
    w = struct.unpack_from('<%dH' % (hlen // 2), bytes(new_outer[:hlen]))
    assert sum(w) & 0xFFFF == 0

    new_raw = bytearray(raw[:OUTER_OFF])
    new_raw += new_outer
    new_raw += raw[OUTER_OFF + OUTER_LEN:]
    assert len(new_raw) == len(raw)
    open(OUT_RAW, 'wb').write(new_raw)
    print('raw same length', len(new_raw) == len(raw), hex(len(new_raw)))

    # gzip like original
    gz = zlib.compressobj(9, zlib.DEFLATED, 16 + zlib.MAX_WBITS)
    gzdata = gz.compress(bytes(new_raw)) + gz.flush()
    print('gzip len', len(gzdata))
    orig = open(os.path.join(BASE, 'baseline', 'ios-on-rmx3366-exp-v1', 'loader-logfix.img'), 'rb').read()
    hdr = bytearray(orig[:2048])
    kernel = gzdata + dtb
    struct.pack_into('<I', hdr, 8, len(kernel))
    out = bytearray()
    out += hdr
    out += kernel
    pad = align(len(out), 4096) - len(out)
    out += b'\x00' * pad
    open(OUT_IMG, 'wb').write(out)
    print('wrote', OUT_IMG, len(out), 'kernel', len(kernel), 'hdr kernel_size', struct.unpack_from('<I', hdr, 8)[0])

if __name__ == '__main__':
    main()