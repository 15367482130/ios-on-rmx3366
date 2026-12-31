import struct, re

b = open('loader_logfix.efi', 'rb').read()
pe = struct.unpack_from('<I', b, 0x3c)[0]
base = struct.unpack_from('<Q', b, pe + 24 + 24)[0]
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


def off2va(o):
    for nm, va, vs, rp, rs in secs:
        if rp <= o < rp + rs:
            return base + va + (o - rp)
    return None


def va2off(v):
    for nm, va, vs, rp, rs in secs:
        if base + va <= v < base + va + rs:
            return rp + (v - (base + va))
    return None


text_sec = [s for s in secs if s[0] == '.text'][0]
_, tva, _, trp, trs = text_sec

words = {}
for i in range(0, trs, 4):
    addr = base + tva + i
    words[addr] = struct.unpack_from('<I', b, trp + i)[0]

targets = {}
for m in re.finditer(rb'oem (?:memmap|clearscreen|sound|recording|screenshot|log)\x00|embedded-panic-log-size\x00|upload\x00', b):
    targets[off2va(m.start())] = m.group()[:-1].decode()
print('targets:', {hex(k): v for k, v in targets.items()})

# map disassembly text lines by address
dis_lines = {}
for ln in open('work/loader_lf.dis').read().splitlines():
    m = re.match(r'([0-9a-f]+):\s+.*', ln)
    if m:
        dis_lines[int(m.group(1), 16)] = ln.strip()


def show_around(center, before=6, after=35):
    a = center - before * 4
    end = center + after * 4
    while a < end:
        print('   ', dis_lines.get(a, f'{a:x}:'))
        a += 4


hits = {}
addrs = sorted(words.keys())
aset = set(addrs)
for a in addrs:
    w = words[a]
    if (w & 0x9f000000) != 0x90000000:
        continue
    rd = w & 31
    immlo = (w >> 29) & 3
    immhi = (w >> 5) & 0x7ffff
    imm = (immhi << 2) | immlo
    if imm & (1 << 20):
        imm -= (1 << 21)
    page = (a & ~0xfff) + (imm << 12)
    # look ahead up to 6 instructions for add rd/rdn = rd, #imm12
    for off in range(4, 28, 4):
        w2 = words.get(a + off)
        if w2 is None:
            continue
        if (w2 & 0xffc00000) == 0x91000000:
            rd2 = w2 & 31
            rn2 = (w2 >> 5) & 31
            if rn2 == rd and rd2 == rd:
                imm12 = (w2 >> 10) & 0xfff
                tgt = page + imm12
                if tgt in targets and targets[tgt] not in hits:
                    hits[targets[tgt]] = a
                    print(f'=== {targets[tgt]} ref at {a:#x} (add at {a+off:#x}) ===')
                    show_around(a + off, 4, 40)
                break

# Also search for panic log base constants: mov/movk pairs producing 0xF...0000 in registers
for a in addrs:
    w = words[a]
    # MOVZ 64-bit: 0xd2800000
    if (w & 0xffe00000) == 0xd2800000:
        imm16 = (w >> 5) & 0xffff
        hw = (w >> 21) & 3
        val = imm16 << (hw * 16)
        # follow movks to same rd
        rd = w & 31
        for off in range(4, 20, 4):
            w2 = words.get(a + off)
            if w2 is None or (w2 & 0xffe0001f) != (0xf2800000 | rd):
                break
            hw2 = (w2 >> 21) & 3
            val |= ((w2 >> 5) & 0xffff) << (hw2 * 16)
        if 0x80000000 <= val <= 0x100000000 and (val & 0xfffff) in (0, 0xf00000, 0xf00000 % 0x100000) and (val & 0xfffff00000):
            if val & 0xf0000000 == 0xf0000000 or (val & 0xffff00000) == 0:
                pass
        if (val & 0xff000000) == 0xf0000000 and (val & 0xfffff) == 0 and val != 0xf0000000:
            print(f'possible PANIC_LOG_BASE {val:#x} at {a:#x}')
            show_around(a, 4, 18)
