import struct, uuid, sys, lzma, lzma as _lz

def guid(b):
    return str(uuid.UUID(bytes_le=b))

def sec_walk(data, p, end, out, ind, depth):
    while p + 4 <= end:
        sz = data[p] | data[p+1] << 8 | data[p+2] << 16
        st = data[p+3]
        hdr = 4
        if sz == 0xFFFFFF:
            if p + 8 > end: break
            sz, = struct.unpack_from('<I', data, p + 4); hdr = 8
        if sz < hdr or p + sz > end + 4: break
        if st == 0x15:
            s = data[p+hdr:p+sz].decode('utf-16le', 'ignore').strip('\x00')
            out.append(ind + '  UI: ' + s)
        elif st == 0x14:
            s = data[p+hdr:p+sz].decode('latin1').strip('\x00')
            out.append(ind + '  VER: ' + s)
        elif st == 0x02:
            g = guid(data[p+hdr:p+hdr+16])
            doff, attr = struct.unpack_from('<HH', data, p+hdr+16)
            sub = p + doff
            payload = data[sub:p+sz]
            if g == 'ee4e5898-3914-4259-9d6e-dc7bd79403cf':
                raw = None
                for skip in (0, 4, 8):
                    try:
                        raw = lzma.decompress(payload[skip:], format=lzma.FORMAT_ALONE); break
                    except Exception as e:
                        err = e
                if raw is None:
                    # try raw stream with filters (x86 lzma2?) print header bytes
                    out.append(ind + '  GUIDED LZMA FAIL hdr=%s' % payload[:16].hex())
                else:
                    out.append(ind + '  [LZMA decompressed %d]' % len(raw))
                    j = raw.find(b'_FVH')
                    if j >= 0 and j - 0x28 >= 0:
                        fv_walk(raw, j - 0x28, len(raw), out, ind + '    ', depth + 1)
                    else:
                        sec_walk(raw, 0, len(raw), out, ind + '    ', depth + 1)
            else:
                out.append(ind + '  GUIDED %s doff=%x attr=%x size=%x' % (g, doff, attr, sz))
                sec_walk(payload, 0, len(payload), out, ind + '    ', depth + 1)
        elif st == 0x17:  # FV image
            j = data.find(b'_FVH', p + hdr, p + sz)
            if j >= 0:
                fv_walk(data, j - 0x28, p + sz, out, ind + '  ', depth + 1)
        elif st == 0x19:  # RAW
            pass
        elif st == 0x10:  # PE32
            pass
        p += (sz + 3) & ~3

def fv_walk(data, off, end, out, ind, depth):
    if depth > 6: return
    if data[off+0x28:off+0x2c] != b'_FVH':
        out.append(ind + 'bad FV'); return
    out.append(ind + '=== FV @%x filesystem=%s' % (off, guid(data[off+0x10:off+0x20])))
    hlen, = struct.unpack_from('<H', data, off + 0x30)
    extoff, = struct.unpack_from('<H', data, off + 0x34)
    p = off + hlen
    if extoff:
        extsz, = struct.unpack_from('<I', data, off + extoff + 16)
        p = off + extoff + extsz
        p = (p + 7) & ~7
    while p + 24 <= end:
        name = data[p:p+16]
        if name == b'\xff'*16 or name == b'\0'*16:
            out.append(ind + '  (free space at %x)' % p); break
        ftype = data[p + 18]; attr = data[p + 19]
        fsize = data[p + 20] | data[p + 21] << 8 | data[p + 22] << 16
        state = data[p + 23]
        if fsize == 0xFFFFFF:
            fsize, = struct.unpack_from('<Q', data, p + 24)
        if fsize < 24 or p + fsize > len(data): 
            out.append(ind + '  bad file size %x at %x' % (fsize, p)); break
        sub = []
        try:
            sec_walk(data, p + 24, p + fsize, sub, ind, depth + 1)
        except Exception as e:
            sub.append(ind + '  secerr %s' % e)
        ui = [x.strip() for x in sub if 'UI:' in x]
        nm = ui[0].split('UI: ')[1] if ui else ''
        out.append(ind + '  FILE %-4s type=%02x attr=%02x size=%7x guid=%s  %s' % (nm[:40], ftype, attr, fsize, guid(name), ' '))
        for s in sub:
            if 'UI:' not in s:
                out.append(s)
        p += (fsize + 7) & ~7

if __name__ == '__main__':
    fn = sys.argv[1]
    data = open(fn, 'rb').read()
    out = []
    i = data.find(b'_FVH')
    fv_walk(data, i - 0x28, len(data), out, '', 0)
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    print('\n'.join(out))