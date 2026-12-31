import struct

b = open('loader_logfix.efi', 'rb').read()
base = 0xa1000000
secs = []
pe = struct.unpack_from('<I', b, 0x3c)[0]
co = pe + 4
n = struct.unpack_from('<H', b, co + 2)[0]
osz = struct.unpack_from('<H', b, co + 16)[0]
opt = co + 20
for i in range(n):
    o = opt + osz + i * 40
    vs, va, rs, rp = struct.unpack_from('<IIII', b, o + 8)
    secs.append((va, vs, rp, rs))


def off2va(p):
    for va0, vs, rp, rs in secs:
        if rp <= p < rp + rs:
            return base + va0 + (p - rp)
    return None


def va2off(va):
    for va0, vs, rp, rs in secs:
        if base + va0 <= va < base + va0 + rs:
            return rp + (va - (base + va0))
    return None


for target in range(0xa100de90, 0xa100dea5):
    ptr = struct.pack('<Q', target)
    p = 0
    while True:
        p = b.find(ptr, p)
        if p < 0:
            break
        pv = off2va(p)
        print(f'ptr to {target:#x} at {pv and hex(pv)} (file {p:#x})')
        if pv and 0xa1011000 <= pv < 0xa1014000:
            q0 = p - 40
            for k in range(14):
                v = struct.unpack_from('<Q', b, q0 + k * 8)[0]
                o2 = va2off(v)
                s = ''
                if o2 is not None:
                    e = b.find(b'\0', o2, o2 + 40)
                    if e > 0:
                        try:
                            s = b[o2:e].decode('ascii')
                        except Exception:
                            pass
                print(f'  field+{q0 + k*8 - pv:+#x}: {v:#x} {s}')
        p += 1
