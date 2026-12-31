import struct, re

b = open('loader_logfix.efi', 'rb').read()
base = 0xa1000000


def w(va):
    return struct.unpack_from('<I', b, va - 0xa1000000 - 0x1000 + 0x400)[0]


def adrp_rd(a):
    x = w(a)
    imm = (((x >> 5) & 0x7ffff) << 2) | ((x >> 29) & 3)
    if imm & (1 << 20):
        imm -= 1 << 21
    return (x & 31), (a & ~0xfff) + (imm << 12)


dis = {}
for ln in open('work/loader_lf.dis').read().splitlines():
    m = re.match(r'([0-9a-f]+):', ln)
    if m:
        dis[int(m.group(1), 16)] = ln.rstrip()

pram_va = base + 0xd000 + (0xc574 - 0xb600)
print('pram str VA', hex(pram_va))
for a in range(base + 0x1000, base + 0xc000, 4):
    x = w(a)
    if (x & 0x9f000000) != 0x90000000:
        continue
    rd, page = adrp_rd(a)
    for off in range(4, 16, 4):
        wm = w(a + off)
        if (wm & 0xffc00000) == 0x91000000 and (wm & 31) == rd and ((wm >> 5) & 31) == rd:
            if page + ((wm >> 10) & 0xfff) == pram_va:
                lo = a - 40 * 4
                hi = a + 60 * 4
                for k in range(lo, hi, 4):
                    if k in dis:
                        print(dis[k])
            break
