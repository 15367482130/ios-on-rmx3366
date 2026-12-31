import struct

b = open(r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\stock\dtb.bin', 'rb').read()
off = b.find(b'\xd0\x0d\xfe\xed')
total = struct.unpack_from('>I', b, off + 4)[0]
blob = b[off:off + total]
off_struct = struct.unpack_from('>I', blob, 8)[0]
off_strings = struct.unpack_from('>I', blob, 12)[0]
strings = blob[off_strings:]
p = off_struct
path = []
while p + 4 <= len(blob):
    tok = struct.unpack_from('>I', blob, p)[0]
    p += 4
    if tok == 1:
        e = blob.find(b'\0', p)
        nm = blob[p:e].decode('utf-8', 'replace')
        p = (e + 1 + 3) & ~3
        path.append(nm)
    elif tok == 2:
        if path:
            path.pop()
    elif tok == 3:
        plen, noff = struct.unpack_from('>II', blob, p)
        p += 8
        val = blob[p:p + plen]
        p = (p + plen + 3) & ~3
        e = strings.find(b'\0', noff)
        pname = strings[noff:e].decode('utf-8', 'replace')
        if path and 'ufs' in path[-1].lower():
            words = [hex(x) for x in struct.unpack('>' + 'I' * (len(val) // 4), val)] if len(val) % 4 == 0 else val.hex()
            print(path[-1], '|', pname, '=', words)
    elif tok == 9:
        break
    else:
        break

print('--- all nodes containing iommus prop ---')
p = off_struct
path = []
while p + 4 <= len(blob):
    tok = struct.unpack_from('>I', blob, p)[0]
    p += 4
    if tok == 1:
        e = blob.find(b'\0', p)
        nm = blob[p:e].decode('utf-8', 'replace')
        p = (e + 1 + 3) & ~3
        path.append(nm)
    elif tok == 2:
        if path:
            path.pop()
    elif tok == 3:
        plen, noff = struct.unpack_from('>II', blob, p)
        p += 8
        val = blob[p:p + plen]
        p = (p + plen + 3) & ~3
        e = strings.find(b'\0', noff)
        pname = strings[noff:e].decode('utf-8', 'replace')
        if pname in ('iommus', 'iommu-map', 'iommu-map-mask'):
            words = [hex(x) for x in struct.unpack('>' + 'I' * (len(val) // 4), val)] if len(val) % 4 == 0 else val.hex()
            print('/'.join(path[-2:]), '|', pname, '=', words)
    elif tok == 9:
        break
    else:
        break
