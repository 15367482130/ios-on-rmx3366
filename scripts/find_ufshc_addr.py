#!/usr/bin/env python3
"""Scan DTB/DTBO blobs for ufshc node and its reg property."""
import os, struct, glob

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'


def scan_fdt(b, off, tag):
    if b[off:off+4] != b'\xd0\x0d\xfe\xed':
        return
    totalsize = struct.unpack_from('>I', b, off+4)[0]
    off_dt_struct = struct.unpack_from('>I', b, off+8)[0]
    off_dt_strings = struct.unpack_from('>I', b, off+12)[0]
    blob = b[off:off+totalsize]
    strings = blob[off_dt_strings:]
    p = off_dt_struct
    depth = 0
    node = []
    while p + 4 <= len(blob):
        tok = struct.unpack_from('>I', blob, p)[0]
        p += 4
        if tok == 1:  # BEGIN_NODE
            end = blob.find(b'\0', p)
            nm = blob[p:end].decode('utf-8', 'replace')
            p = end + 1
            p = (p + 3) & ~3
            node.append(nm)
            if 'ufs' in nm.lower():
                print(f'{tag}: NODE {"/".join(node)}')
        elif tok == 2:  # END_NODE
            node.pop()
            depth -= 1
        elif tok == 3:  # PROP
            plen, nameoff = struct.unpack_from('>II', blob, p)
            p += 8
            val = blob[p:p+plen]
            p += (plen + 3) & ~3
            e = strings.find(b'\0', nameoff)
            pname = strings[nameoff:e].decode('utf-8', 'replace')
            if 'ufs' in '/'.join(node).lower() and pname in ('reg', 'compatible', 'reg-names'):
                if pname == 'reg':
                    words = [f'{x:08x}' for x in struct.unpack('>' + 'I'*(len(val)//4), val)]
                    print(f'    reg = {" ".join(words)}')
                else:
                    print(f'    {pname} = {val.split(b"\\0")[0].decode("utf-8","replace")}')
        elif tok == 9:  # END
            break
        else:
            break


paths = [
    os.path.join(BASE, 'baseline', 'gz', 'dtbo.img'),
    os.path.join(BASE, 'baseline', 'stock', 'dtbo.img'),
    os.path.join(BASE, 'baseline', 'stock', 'dtb.bin'),
]
paths += glob.glob(os.path.join(BASE, 'work', '*.dtb'))
for path in paths:
    if not os.path.exists(path):
        continue
    b = open(path, 'rb').read()
    print('===', path, len(b))
    if b[:4] == b'\xd7\xb7\xab\x1e':
        magic, total_size, entry_offset, entry_size, entry_count, dt_entries_offset, page_size = struct.unpack_from('>7I', b, 0)
        print(f'DTBO BE total={total_size:x} count={entry_count} page={page_size:x}')
        i = 0
        seen = 0
        while True:
            j = b.find(b'\xd0\x0d\xfe\xed', i)
            if j < 0:
                break
            scan_fdt(b, j, os.path.basename(path) + f'@{j:x}')
            seen += 1
            sz = struct.unpack_from('>I', b, j+4)[0]
            i = j + max(sz & ~3, 4)
        print('FDT blobs scanned:', seen)
    else:
        i = 0
        while True:
            i = b.find(b'\xd0\x0d\xfe\xed', i)
            if i < 0:
                break
            scan_fdt(b, i, os.path.basename(path) + f'@{i:x}')
            i += 4
