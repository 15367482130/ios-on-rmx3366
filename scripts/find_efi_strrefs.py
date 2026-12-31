import struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

P = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/loader_logfix.efi'
b = open(P, 'rb').read()
e = struct.unpack_from('<I', b, 0x3c)[0]
co = e + 4
n = struct.unpack_from('<H', b, co + 2)[0]
osz = struct.unpack_from('<H', b, co + 16)[0]
opt = co + 20
BASE = struct.unpack_from('<Q', b, opt + 24)[0]
secs = []
for i in range(n):
    o = opt + osz + i * 40
    nm = b[o:o + 8].rstrip(b'\0').decode()
    vs, va, rs, rp = struct.unpack_from('<IIII', b, o + 8)
    secs.append((nm, va, vs, rp, rs))
print('ImageBase', hex(BASE))
for s in secs:
    print(' ', s[0], 'VA', hex(s[1]), 'vsize', hex(s[2]), 'raw', hex(s[3]), 'rsize', hex(s[4]))

def off2va(off):
    for nm, va, vs, rp, rs in secs:
        if rp <= off < rp + rs:
            return BASE + va + (off - rp)
    return None

STRS = [
    'ufs: no partition information: the block service is off',
    'ufs: no partition information in this UEFI',
    'ufs: block service: %d partitions and %d units',
    'ufs: darwin: no write will be served: %s',
    'ufs: darwin (LBA %d..%d of unit 0): its blocks from %d on may be written this run',
    'ufs: GPT fallback',
]
targets = {}
for s in STRS:
    off = b.find(s.encode())
    if off >= 0:
        va = off2va(off)
        print(f'str {s[:52]!r} off={off:#x} VA={va:#x}')
        if va:
            targets[va] = s[:48]

TEXT = [x for x in secs if x[0] == '.text'][0]
code = b[TEXT[3]:TEXT[3] + TEXT[4]]
insns = list(Cs(CS_ARCH_ARM64, CS_MODE_ARM).disasm(code, BASE + TEXT[1]))
for i, ins in enumerate(insns):
    if ins.mnemonic != 'adrp' or '#' not in ins.op_str:
        continue
    try:
        page = int(ins.op_str.split('#')[1], 0)
    except ValueError:
        continue
    reg = ins.op_str.split(',')[0]
    for j in range(i + 1, min(i + 6, len(insns))):
        q = insns[j]
        if q.mnemonic == 'add' and q.op_str.startswith(reg + ',') and '#' in q.op_str:
            try:
                imm = int(q.op_str.split('#')[-1], 0)
            except ValueError:
                continue
            va = page + imm
            if va in targets:
                print(f'=== REF {targets[va]!r} adrp@{ins.address:#x} add@{q.address:#x}')
                for z in insns[max(0, i - 5): j + 8]:
                    print(f'  {z.address:08x}: {z.bytes.hex():<8} {z.mnemonic} {z.op_str}')
            break
