import struct, uuid, lzma, zlib, os

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
RAW = os.path.join(BASE, 'baseline', 'loader_payload_raw.bin')
DTB = os.path.join(BASE, 'baseline', 'loader_dtb.bin')
UFS = os.path.join(BASE, 'work', 'hkos_part_dxe.efi')
OUT_IMG = os.path.join(BASE, 'work', 'loader-partdxe.img')
OUT_RAW = os.path.join(BASE, 'work', 'raw-partdxe.bin')

# official UFSDxe.depex from Device-Binaries (kebab): PUSH GUID f4e5c7d0-d239-47cb-aacd-7f66ef763238; END
DEPEX_BYTES = bytes.fromhex('02215B4E965964D2118E3900A0C969723B0308')  # PUSH gEfiBlockIo; END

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
    hdr[17] = 0xAA
    hdr[16] = 0
    hdr[16] = (state + 0xAA - sum8(hdr)) & 0xFF
    assert (sum8(hdr) - state - hdr[17]) & 0xFF == 0
    return bytes(hdr) + body

def fv_fix_checksum(fv_bytearray):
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
    OUTER_OFF = 0xB0
    OUTER_LEN = 0x300000
    outer = bytearray(raw[OUTER_OFF:OUTER_OFF + OUTER_LEN])

    hlen = struct.unpack_from('<H', outer, 0x30)[0]
    p1 = hlen
    f1sz = outer[p1 + 20] | outer[p1 + 21] << 8 | outer[p1 + 22] << 16
    p2 = align(p1 + f1sz, 8)
    f2sz = outer[p2 + 20] | outer[p2 + 21] << 8 | outer[p2 + 22] << 16
    print('outer file1 @%x sz=%x  file2 @%x sz=%x' % (p1, f1sz, p2, f2sz))

    # --- decompress original inner FV (LZMA GUIDED)
    secp = p2 + 24
    assert outer[secp + 3] == 0x02
    sec_sz = outer[secp] | outer[secp + 1] << 8 | outer[secp + 2] << 16
    doff = struct.unpack_from('<H', outer, secp + 20)[0]
    assert doff == 0x18, hex(doff)
    stream = bytes(outer[secp + 24:secp + sec_sz])
    inner = bytearray(lzma.decompress(stream, format=lzma.FORMAT_ALONE))
    fv = 8
    assert inner[fv + 0x28:fv + 0x2c] == b'_FVH'
    fvlen = struct.unpack_from('<Q', inner, fv + 32)[0]
    hlen2 = struct.unpack_from('<H', inner, fv + 0x30)[0]
    extoff = struct.unpack_from('<H', inner, fv + 0x34)[0]
    extsz = struct.unpack_from('<I', inner, fv + extoff + 16)[0]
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
    assert p == last_end

    # --- build UFSDxe FFS file (official depex: PUSH GUID; END)
    ui = mk_section(0x15, 'HKOSPartDxe'.encode('utf-16le') + b'\x00\x00')
    dep = mk_section(0x13, DEPEX_BYTES)
    pe = mk_section(0x10, ufs)
    body = ui + dep + pe
    body = body + b'\x00' * ((-len(body)) & 3)
    ffs = mk_ffs_file('D5F2B7A1-3C4E-4F80-9B12-6E8F0A1C2D33', 0x07, 0x00, body)
    print('UFSDxe FFS file size', len(ffs), hex(len(ffs)))
    assert len(ffs) % 4 == 0

    # --- grow inner FV
    new_fv_len = align(fvlen + len(ffs) + 0x2000, 0x1000)
    delta = new_fv_len - fvlen
    new_inner = bytearray(inner[:last_end])
    new_inner += ffs
    new_inner += b'\xff' * (8 + new_fv_len - len(new_inner))
    assert len(new_inner) == 8 + new_fv_len
    struct.pack_into('<Q', new_inner, fv + 32, new_fv_len)
    nb, bl = struct.unpack_from('<II', new_inner, fv + 56)
    assert nb * bl == fvlen, (nb, bl, fvlen)
    assert new_fv_len % bl == 0
    struct.pack_into('<I', new_inner, fv + 56, new_fv_len // bl)
    ck = fv_fix_checksum(memoryview(new_inner)[fv:])
    print('new inner FV len', hex(new_fv_len), 'delta', hex(delta), 'hdr cksum', hex(ck))

    # --- recompress LZMA (alone), then patch header: real uncompressed size in bytes 5..12
    filt = [{'id': lzma.FILTER_LZMA1, 'dict_size': 0x01000000, 'lc': 3, 'lp': 0, 'pb': 2, 'mode': lzma.MODE_NORMAL, 'nice_len': 128}]
    tmp = lzma.compress(bytes(new_inner), format=lzma.FORMAT_ALONE, filters=filt)
    new_stream = bytearray(tmp)
    oldsz = struct.unpack_from('<Q', new_stream, 5)[0]
    print('liblzma header usize field =', hex(oldsz))
    struct.pack_into('<Q', new_stream, 5, len(new_inner))
    new_stream = bytes(new_stream)
    assert new_stream[0] == 0x5D
    assert struct.unpack_from('<Q', new_stream, 5)[0] == len(new_inner)
    # roundtrip after patch
    dec = lzma.decompress(new_stream, format=lzma.FORMAT_ALONE)
    assert dec == bytes(new_inner)
    # emulate EDK2 GetDecodedSizeOfBuf: bytes 5..12 as LE u64, must be <= 0xFFFFFFFF
    assert 0 < len(new_inner) <= 0xFFFFFFFF
    print('lzma stream old', len(stream), 'new', len(new_stream), 'usize', hex(len(new_inner)))

    # --- rebuild outer file2
    new_sec_sz = 24 + len(new_stream)
    assert new_sec_sz < 0xFFFFFF
    new_sec = bytes([new_sec_sz & 0xFF, (new_sec_sz >> 8) & 0xFF, (new_sec_sz >> 16) & 0xFF, 0x02])
    new_sec += bytes.fromhex('98584eee143959429d6edc7bd79403cf')
    new_sec += struct.pack('<HH', 0x18, 0x0001)
    new_sec += new_stream
    assert len(new_sec) == new_sec_sz

    f2name = bytes(outer[p2:p2 + 16])
    f2 = bytearray(24)
    f2[0:16] = f2name
    f2[18] = 0x0B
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
    assert p2 + total2 <= OUTER_LEN

    new_outer = bytearray(outer[:p2])
    new_outer += newfile2
    new_outer += b'\xff' * (OUTER_LEN - len(new_outer))
    assert len(new_outer) == OUTER_LEN
    w = struct.unpack_from('<%dH' % (hlen // 2), bytes(new_outer[:hlen]))
    assert sum(w) & 0xFFFF == 0

    new_raw = bytearray(raw[:OUTER_OFF])
    new_raw += new_outer
    new_raw += raw[OUTER_OFF + OUTER_LEN:]
    assert len(new_raw) == len(raw)
    open(OUT_RAW, 'wb').write(new_raw)
    print('wrote raw', OUT_RAW, hex(len(new_raw)))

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
