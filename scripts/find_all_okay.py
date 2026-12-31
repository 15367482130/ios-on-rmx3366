import re
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

b = open('loader_logfix.efi', 'rb').read()
code = b[0x400:0x400 + 0xb018]
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
ins = list(md.disasm(code, 0xa1001000))

okays = set()
for m in re.finditer(rb'OKAY\x00', b):
    o = m.start()
    if 0xb600 <= o < 0xf400:
        va = 0xa1000000 + 0xd000 + (o - 0xb600)
        okays.add(va)
        print('OKAY string VA', hex(va))
print('xnuloader string offsets:', [hex(m.start()) for m in re.finditer(rb'xnuloader', b)])

refs = []
for idx, i in enumerate(ins):
    if i.mnemonic != 'adrp':
        continue
    ps = i.op_str.split(',')
    rd = ps[0].strip()
    pg = int(ps[1].strip().lstrip('#'), 16)
    for j in range(idx + 1, min(idx + 12, len(ins))):
        if ins[j].mnemonic == 'add':
            jp = [p.strip() for p in ins[j].op_str.split(',')]
            if jp[1] == rd and jp[2].startswith('#'):
                tva = pg + int(jp[2][1:], 0)
                if tva in okays:
                    refs.append((ins[j].address, 'OKAY', tva))
                    break
            break

from collections import defaultdict
by_va = defaultdict(list)
for a, s, v in refs:
    by_va[v].append(a)
for v, addrs in by_va.items():
    print(f'VA {v:#x} referenced at: {[hex(a) for a in addrs]}')
