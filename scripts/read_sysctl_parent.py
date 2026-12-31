import struct

itn = open('baseline/ios-on-rmx3366-exp-v1/itn-exp.bin', 'rb').read()
ksize = struct.unpack_from('<I', itn, 8 + 16)[0]
k = itn[32:32 + ksize]
ncmd = struct.unpack_from('<I', k, 16)[0]
off = 32
segs = []
for i in range(ncmd):
    cmd, cmdsize = struct.unpack_from('<II', k, off)
    if cmd == 0x19:
        name = k[off + 8:off + 24].rstrip(b'\0').decode()
        vmaddr, vmsize, fileoff, filesize = struct.unpack_from('<QQQQ', k, off + 24)
        segs.append((name, vmaddr, vmsize, fileoff, filesize))
    off += cmdsize


def va2off(v):
    for n, vm, vms, fo, fs in segs:
        if vm <= v < vm + vms:
            return fo + (v - vm)
    return None


def segname(v):
    for n, vm, vms, fo, fs in segs:
        if vm <= v < vm + vms:
            return n
    return None


def get_cstr(va):
    o = va2off(va)
    if o is None:
        return None
    e = k.find(b'\0', o)
    s = k[o:e]
    if 0 < len(s) < 80 and all(32 <= c < 127 for c in s):
        return s.decode()
    return None


# dump qwords around var_save oid struct
for offq in range(0x1fac60, 0x1facf0, 8):
    v = struct.unpack_from('<Q', k, offq)[0]
    s = get_cstr(v) if segname(v) == '__TEXT' else None
    extra = f' str="{s}"' if s else (f' seg={segname(v)}' if segname(v) else '')
    print(f'{offq:#x} (rel name {offq - 0x1fac88:+#x}): {v:#x}{extra}')

# find which qword in struct is parent oid (a __DATA or __DATA_CONST pointer to a struct whose +24 qword is a short string)
print('--- candidate parent oids ---')
for offq in range(0x1fac60, 0x1fac90, 8):
    pv = struct.unpack_from('<Q', k, offq)[0]
    po = va2off(pv)
    if po is None:
        continue
    # scan first 10 qwords of candidate struct for a string pointer
    for inner in range(0, 80, 8):
        qv = struct.unpack_from('<Q', k, po + inner)[0]
        qs = get_cstr(qv)
        if qs:
            print(f'parent ptr at rel {offq - 0x1fac88:+#x} -> struct {pv:#x} has string at +{inner}: {qs!r}')
