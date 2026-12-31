import struct

b = open('loader_logfix.efi', 'rb').read()
base = 0xa1000000
# map VA -> file offset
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


def va2off(va):
    for va0, vs, rp, rs in secs:
        if base + va0 <= va < base + va0 + rs:
            return rp + (va - (base + va0))
    return None


# find pointers in .data pointing to "darwin" string or platform name
import re
for m in re.finditer(rb'darwin\x00', b):
    va = base + m.start() + 0  # compute via va mapping
for m in re.finditer(rb'darwin\x00', b):
    fo = m.start()
    va = None
    for va0, vs, rp, rs in secs:
        if rp <= fo < rp + rs:
            va = base + va0 + (fo - rp)
    print('darwin str VA', hex(va))
    ptr = struct.pack('<Q', va)
    for p in range(len(b) - 8):
        if b.startswith(ptr, p):
            pva = va2off(base + va0) if False else None
            # find VA of this pointer location
            for va0, vs, rp, rs in secs:
                if rp <= p < rp + rs:
                    pva = base + va0 + (p - rp)
            print(f'  pointer to darwin at VA {pva:#x}; surrounding qwords:')
            q0 = p - 32
            for k in range(8):
                v = struct.unpack_from('<Q', b, q0 + k * 8)[0]
                # check if v is VA of a string
                s = ''
                o2 = va2off(v)
                if o2 is not None and 0 < o2 < len(b):
                    end = b.find(b'\0', o2, o2 + 40)
                    if end > 0:
                        try:
                            s = b[o2:end].decode('ascii')
                        except Exception:
                            s = ''
                print(f'    {q0 + k*8 - p:+#x} (VA {base + 0:#x}): {v:#x} {s}')
