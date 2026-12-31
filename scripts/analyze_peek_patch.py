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
    print(nm, f'va={va:#x} vs={vs:#x} rp={rp:#x} rs={rs:#x}')


def off2va(o):
    for nm, va, vs, rp, rs in secs:
        if rp <= o < rp + rs:
            return va + (o - rp)
    return None


targets = {}
for m in re.finditer(rb'oem (?:memmap|clearscreen|sound|recording|screenshot|log)\x00|embedded-panic-log-size\x00|upload\x00', b):
    targets[off2va(m.start())] = m.group()[:-1].decode()
print('targets:', {hex(k): v for k, v in targets.items()})

lines = open('work/loader_lf.dis').read().splitlines()
insns = []
for ln in lines:
    m = re.match(r'\s*([0-9a-f]+):\s+(\S+)\s*(.*)', ln)
    if m:
        insns.append((int(m.group(1), 16), m.group(2), m.group(3)))

for i, (addr, op, args) in enumerate(insns):
    if op != 'adrp':
        continue
    m = re.match(r'x(\d+),\s*(0x[0-9a-f]+)', args)
    if not m:
        continue
    reg = m.group(1)
    page = int(m.group(2), 16)
    for j in range(i + 1, min(i + 6, len(insns))):
        a2, op2, ar2 = insns[j]
        m2 = re.match(r'x' + reg + r',\s*x' + reg + r',\s*#(0x[0-9a-f]+)', ar2)
        if op2 == 'add' and m2:
            va = page + int(m2.group(1), 16)
            if va in targets:
                print(f'=== {targets[va]} referenced at {a2:#x} ===')
                for k in range(max(0, j - 2), min(len(insns), j + 30)):
                    print(f'  {insns[k][0]:#x}: {insns[k][1]} {insns[k][2]}')
            break

for idx, (addr, op, args) in enumerate(insns):
    if op in ('mov', 'movz', 'movk') and ('#0xf3f0' in args or '#0xf000' in args or '#0xf400' in args):
        ctx = ' | '.join(f'{insns[k][0]:#x}: {insns[k][1]} {insns[k][2]}' for k in range(max(0, idx - 4), min(len(insns), idx + 5)))
        print('CONST:', ctx)
