import struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

b = open(r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\loader_logfix.efi', 'rb').read()
e = struct.unpack_from('<I', b, 0x3c)[0]
coff = e + 4
ns = struct.unpack_from('<H', b, coff + 2)[0]
osz = struct.unpack_from('<H', b, coff + 16)[0]
opt = coff + 20
ib = struct.unpack_from('<Q', b, opt + 24)[0]
secs = []
for i in range(ns):
    o = opt + osz + i * 40
    nm = b[o:o + 8].rstrip(b'\0').decode('latin1')
    vs, va, rs, rp = struct.unpack_from('<IIII', b, o + 8)
    ch = struct.unpack_from('<I', b, o + 36)[0]
    secs.append((nm, va, vs, rp, rs, ch))


def o2v(o):
    for nm, va, vs, rp, rs, ch in secs:
        if rp <= o < rp + rs:
            return ib + va + (o - rp)


target = o2v(b.find(b'boot-epoch'))
print('boot-epoch VA', hex(target), 'ImageBase', hex(ib))
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
for nm, va, vs, rp, rs, ch in secs:
    if not ch & 0x20000000:
        continue
    insns = list(md.disasm(b[rp:rp + rs], ib + va))
    for i, ins in enumerate(insns):
        if ins.mnemonic == 'add' and '#0x' in ins.op_str:
            reg = ins.op_str.split(',')[0]
            for p in insns[max(0, i - 5):i]:
                if p.mnemonic == 'adrp' and p.op_str.startswith(reg + ','):
                    if int(p.op_str.split('#')[1], 16) + int(ins.op_str.split('#')[1], 16) == target:
                        print('REF', nm, hex(p.address), hex(ins.address))
                        for q in insns[max(0, i - 30):i + 15]:
                            print(' ', hex(q.address), q.mnemonic, q.op_str)
