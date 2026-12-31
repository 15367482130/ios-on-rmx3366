import struct

itn = open('baseline/ios-on-rmx3366-exp-v1/itn-exp.bin', 'rb').read()
ksize = struct.unpack_from('<I', itn, 8 + 16)[0]
k = itn[32:32 + ksize]
assert k[:4] == b'\xcf\xfa\xed\xfe'
ncmd = struct.unpack_from('<I', k, 16)[0]
off = 32
segs = []
for i in range(ncmd):
    cmd, cmdsize = struct.unpack_from('<II', k, off)
    if cmd == 0x19:  # LC_SEGMENT_64
        name = k[off + 8:off + 24].rstrip(b'\0').decode()
        vmaddr, vmsize, fileoff, filesize = struct.unpack_from('<QQQQ', k, off + 24)
        segs.append((name, vmaddr, vmsize, fileoff, filesize))
    off += cmdsize
print('segments:', [(s[0], hex(s[1]), hex(s[3]), hex(s[4])) for s in segs])


def off2va(o):
    for n, vm, vms, fo, fs in segs:
        if fo <= o < fo + fs:
            return vm + (o - fo)
    return None


def va2off(v):
    for n, vm, vms, fo, fs in segs:
        if vm <= v < vm + vms:
            return fo + (v - vm)
    return None


needle = b"the data volume's saver"
desc_off = k.find(needle)
desc_va = off2va(desc_off) if desc_off >= 0 else None
print('desc string fileoff', hex(desc_off) if desc_off >= 0 else None, 'va', hex(desc_va) if desc_va else None)

if desc_va:
    ptr = struct.pack('<Q', desc_va)
    s = 0
    while True:
        i = k.find(ptr, s)
        if i < 0:
            break
        s = i + 1
        q = [struct.unpack_from('<Q', k, i + d)[0] for d in range(-48, 40, 8)]
        strs = []
        for val in q:
            vo = va2off(val)
            if vo is not None:
                end = k.find(b'\0', vo)
                ss = k[vo:end]
                if 1 < len(ss) < 60 and all(32 <= c < 127 for c in ss):
                    strs.append(ss.decode())
        print('xref at fileoff', hex(i), 'qwords from -48:', [hex(x) for x in q], 'strs:', strs)

# Also list all string addresses near "var_save" to see sibling oid names
p2 = k.find(b'var_save\x00')
print('var_save string at', hex(p2) if p2 >= 0 else None, 'va', hex(off2va(p2)) if p2 >= 0 and off2va(p2) else None)
if p2 >= 0 and off2va(p2):
    v = off2va(p2)
    # search pointer to v (oid_name at some offset)
    pp = struct.pack('<Q', v)
    s = 0
    while True:
        j = k.find(pp, s)
        if j < 0:
            break
        s = j + 1
        # check if nearby has handler-like text pointer
        q = [struct.unpack_from('<Q', k, j + d)[0] for d in range(-24, 48, 8)]
        print('ptr-to-var_save at', hex(j), [hex(x) for x in q])
