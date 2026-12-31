import struct, uuid, sys, lzma, io

FFS_GUIDs = {
    '8c8ce578-8a3d-4f1c-9935-896185c32dd3': 'FFS2 (LZMA)',
    '1ba0062e-c779-4582-8566-336ae8f78f09': 'FFS3',
    'ee4e5898-3914-4259-9d6e-dc7bd79403cf': 'LZMA GUIDED',
    '3d532050-5cda-4fd0-879e-0f7f630d5afb': 'FFS?',
}
SEC_GUIDs = {
    'ee4e5898-3914-4259-9d6e-dc7bd79403cf': 'LZMA',
    'd42ae6bd-1352-4bfb-909a-ca72a6eae889': 'LZMA_F86',
    'a31280ad-481e-41b6-95e8-127f4c984779': 'TIANO',
    '6d582d76-6b12-4f7a-b8bf-0cc9c9e0d4b0': '??',
    '9e21fe65-f0b1-11d2-8409-0000f81ef32e': '??',
}

def guid(b):
    return str(uuid.UUID(bytes_le=b))

def parse_fv(data, off, end, depth=0):
    ind = '  ' * depth
    if data[off+0x28:off+0x2c] != b'_FVH':
        print(ind, 'no _FVH at', hex(off)); return
    hlen, = struct.unpack_from('<H', data, off + 0x30)
    fvlen, = struct.unpack_from('<Q', data, off + 0x20)[0:1] if False else (struct.unpack_from('<Q', data, off + 0x20)[0],)
    # extended header size at 0x38? keep simple
    fvlen = struct.unpack_from('<Q', data, off + 0x20)[0] if False else struct.unpack_from('<Q', data, off + 0x20)[0]
    # FVB length: for FFS2 header 0x38 is ext hdr offset, at off+0x30 blocksize etc. Use block map?
    # Try: FV length at off+0x20 is block count? We'll compute by scanning FFS
    p = off + hlen
    # walk files
    while p + 24 <= end:
        # align 8
        name = data[p:p+16]
        if name == b'\xff'*16 or name == b'\0'*16:
            # find next FV or end
            nxt = data.find(b'_FVH', p + 8, min(end, p + 0x200000))
            break
        hdr_csum, fsize, ftype, attr = struct.unpack_from('<HBB B', data, p + 0x10) if False else (None, None, None, None)
        # FFS header: 16 name + 2 integrity + 1 type + 1 attr + 3 size + 1 state = 24
        hdr_csum, = struct.unpack_from('<H', data, p + 16)
        ftype = data[p + 18]
        attr = data[p + 19]
        fsize = data[p + 20] | data[p + 21] << 8 | data[p + 22] << 16
        state = data[p + 23]
        if fsize == 0xFFFFFF:
            fsize, = struct.unpack_from('<Q', data, p + 24)
        g = guid(name)
        # try get UI name from section
        fend = p + fsize
        ui = ''
        # parse sections within file
        try:
            ui = sec_names(data, p + 24, fend, depth)
        except Exception as e:
            ui = '<err %s>' % e
        print(ind + 'FILE type=%02x attr=%02x size=%x state=%02x guid=%s %s' % (ftype, attr, fsize, state, g, ui))
        if fsize < 24:
            break
        p += (fsize + 7) & ~7
    return

def sec_names(data, p, end, depth):
    names = []
    while p + 4 <= end:
        sz = data[p] | data[p+1] << 8 | data[p+2] << 16
        st = data[p+3]
        if sz == 0xFFFFFF:
            sz, = struct.unpack_from('<I', data, p + 4)
            hdr = 8
        else:
            hdr = 4
        if sz < hdr: break
        if st == 0x15:  # USER_INTERFACE
            # utf16 string
            s = data[p+hdr:p+sz].decode('utf-16le', 'ignore')
            names.append(s.strip('\x00'))
        elif st == 0x17:  # FIRMWARE_VOLUME_IMAGE
            pass
        elif st == 0x02:  # GUID_DEFINED
            g = guid(data[p+hdr:p+hdr+16])
            doff, = struct.unpack_from('<H', data, p+hdr+16)
            sub = p + hdr + doff
            if g in ('ee4e5898-3914-4259-9d6e-dc7bd79403cf',):
                names.append('LZMA[')
                raw = None
                for skip in (0, 4, 8):
                    try:
                        raw = lzma.decompress(data[sub+skip:p+sz], format=lzma.FORMAT_ALONE)
                        names.append('(skip%d)' % skip)
                        break
                    except Exception as e:
                        err = e
                if raw is None:
                    names.append('lzmaerr %s' % err)
                else:
                    n = len(raw)
                    # inner is FV?
                    j = raw.find(b'_FVH')
                    if j >= 0:
                        names.append('FVin@%x ' % (j - 0x28))
                        try:
                            import tempfile
                            parse_fv_mem(raw, j - 0x28, len(raw), depth + 1, names)
                        except Exception as e:
                            names.append('innererr %s' % e)
                    else:
                        names.append(inner_names(raw, depth+1))
                names.append(']')
        p += (sz + 3) & ~3
    return ' '.join(names)

def inner_names(raw, depth):
    out = []
    p = 0
    n = len(raw)
    while p + 4 <= n:
        sz = raw[p] | raw[p+1] << 8 | raw[p+2] << 16
        st = raw[p+3]
        hdr = 4
        if sz == 0xFFFFFF:
            sz, = struct.unpack_from('<I', raw, p + 4); hdr = 8
        if sz < hdr or p + sz > n: break
        if st == 0x15:
            out.append(raw[p+hdr:p+sz].decode('utf-16le', 'ignore').strip('\x00'))
        elif st == 0x02:
            g = guid(raw[p+hdr:p+hdr+16])
            doff, = struct.unpack_from('<H', raw, p+hdr+16)
            out.append('{GUID %s}' % g)
        p += (sz + 3) & ~3
    return ' '.join(out)

if __name__ == '__main__':
    fn = sys.argv[1]
    data = open(fn, 'rb').read()
    print(fn, len(data))
    pos = 0
    while True:
        i = data.find(b'_FVH', pos)
        if i < 0: break
        fv = i - 0x28
        print('=== FV at', hex(fv), 'filesize', hex(len(data)))
        try:
            parse_fv(data, fv, len(data), 0)
        except Exception as e:
            print('fv err', e)
        pos = i + 4
        if pos > len(data): break
        if len(sys.argv) > 2 and fv != int(sys.argv[2], 16): continue