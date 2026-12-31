import struct, re

b = open('loader_logfix.efi', 'rb').read()


def w(va):
    return struct.unpack_from('<I', b, va - 0xa1000000 - 0x1000 + 0x400)[0]


def adrp_rd(a):
    x = w(a)
    imm = (((x >> 5) & 0x7ffff) << 2) | ((x >> 29) & 3)
    if imm & (1 << 20):
        imm -= 1 << 21
    return (x & 31), (a & ~0xfff) + (imm << 12)


def cstr(va):
    if 0xa100d000 <= va < 0xa1011000:
        o = va - 0xa1000000 - 0xd000 + 0xb600
        return b[o:b.index(b'\0', o)].decode('latin1', 'replace')
    return '?'


r, p = adrp_rd(0xa1007838)
print('staged_data addr =', hex(p + (w(0xa100783c) >> 10 & 0xfff)))
r2, p2 = adrp_rd(0xa1007848)
print('staged_len addr =', hex(p2 + 744))

dis = {}
for ln in open('work/loader_lf.dis').read().splitlines():
    m = re.match(r'([0-9a-f]+):', ln)
    if m:
        dis[int(m.group(1), 16)] = ln.rstrip()
for a in range(0xa1004e60, 0xa1004eac, 4):
    print(dis[a])

r3, p3 = adrp_rd(0xa1004eb4)
print('prop name at 4eb4:', cstr(p3 + (w(0xa1004eb8) >> 10 & 0xfff)))

sva = 0xa100e340
for a in range(0xa1006000, 0xa1007000, 4):
    x = w(a)
    if (x & 0x9f000000) == 0x90000000:
        rd, pg = adrp_rd(a)
        w2 = w(a + 4)
        if (w2 & 0xffc00000) == 0x91000000 and (w2 & 31) == rd and ((w2 >> 5) & 31) == rd and pg + (w2 >> 10 & 0xfff) == sva:
            for off in range(8, 28, 4):
                wb = w(a + off)
                if (wb & 0xff000010) == 0x54000000:
                    imm19 = (wb >> 5) & 0x7ffff
                    if imm19 & (1 << 18):
                        imm19 -= 1 << 19
                    print('screenshot str ref at', hex(a), 'branch at', hex(a + off), 'cond', wb & 0xf, 'target', hex(a + off + imm19 * 4))
