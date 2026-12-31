import struct, re

b = open('loader_logfix.efi', 'rb').read()
base = 0xa1000000
pe = struct.unpack_from('<I', b, 0x3c)[0]
co = pe + 4
nsec = struct.unpack_from('<H', b, co + 2)[0]
osz = struct.unpack_from('<H', b, co + 16)[0]
opt = co + 20
secs = []
for i in range(nsec):
    o = opt + osz + i * 40
    nm = b[o:o + 8].rstrip(b'\0').decode()
    vs, va, rs, rp = struct.unpack_from('<IIII', b, o + 8)
    secs.append((nm, va, vs, rp, rs))

text = [s for s in secs if s[0] == '.text'][0]
_, tva, _, trp, trs = text


def w_at(va):
    return struct.unpack_from('<I', b, trp + (va - base - tva))[0]


dis = {}
for ln in open('work/loader_lf.dis').read().splitlines():
    m = re.match(r'([0-9a-f]+):', ln)
    if m:
        dis[int(m.group(1), 16)] = ln.rstrip()


def adrp_page(addr):
    w = w_at(addr)
    rd = w & 31
    imm = (((w >> 5) & 0x7ffff) << 2) | ((w >> 29) & 3)
    if imm & (1 << 20):
        imm -= 1 << 21
    return rd, (addr & ~0xfff) + (imm << 12)


# for each target string, find exact add x10 that completes it
strs = {}
import re as _re
for m in _re.finditer(rb'(?:oem (?:memmap|clearscreen|sound|recording|screenshot|log)|upload)\x00', b):
    for nm, va, vs, rp, rs in secs:
        if rp <= m.start() < rp + rs:
            strs[m.group()[:-1].decode()] = base + va + (m.start() - rp)

for name, sva in strs.items():
    found = None
    for va in range(base + tva, base + tva + trs - 40, 4):
        w = w_at(va)
        if (w & 0x9f000000) != 0x90000000:
            continue
        rd, page = adrp_page(va)
        if rd != 10:
            continue
        w2 = w_at(va + 4)
        if (w2 & 0xffc00000) != 0x91000000 or (w2 & 31) != 10 or ((w2 >> 5) & 31) != 10:
            continue
        if page + ((w2 >> 10) & 0xfff) != sva:
            continue
        # find b.eq within next 6 instructions
        for off in range(8, 36, 4):
            wb = w_at(va + off)
            if (wb & 0xff000010) == 0x54000000:  # b.cond
                cond = wb & 0xf
                if cond == 0:  # EQ
                    imm19 = (wb >> 5) & 0x7ffff
                    if imm19 & (1 << 18):
                        imm19 -= 1 << 19
                    tgt = va + off + imm19 * 4
                    found = (va, tgt)
                    break
        break
    print(f'{name}: cmp done near {found[0] if found else None}, handler={hex(found[1]) if found else None}')
    if found:
        h = found[1]
        for a in range(h, h + 96, 4):
            print('   ', dis.get(a, hex(a)))
