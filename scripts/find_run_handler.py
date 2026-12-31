import struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

b = open('loader_logfix.efi', 'rb').read()
for s in (b'idle\0', b'running\0', b'returned\0', b'not-started\0', b'== XNULOADER run (usb) ==', b'kernel loaded at pa', b'jumping to'):
    o = b.find(s)
    va = (0xa1000000 + 0xd000 + (o - 0xb600)) if (o >= 0 and 0xb600 <= o < 0xf400) else None
    print(s, 'file off', hex(o) if o >= 0 else None, 'VA', hex(va) if va else None)

code = b[0x400:0x400 + 0xb018]
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
ins = list(md.disasm(code, 0xa1001000))
addr_idx = {ins[k].address: k for k in range(len(ins))}

for needle in (b'== XNULOADER run (usb) ==', b'kernel loaded at pa'):
    o = b.find(needle)
    if o < 0:
        continue
    tva = 0xa1000000 + 0xd000 + (o - 0xb600)
    print('--- xrefs to', needle, hex(tva))
    for idx in range(len(ins)):
        i = ins[idx]
        if i.mnemonic != 'adrp':
            continue
        ps = i.op_str.split(',')
        rd = ps[0].strip()
        pg = int(ps[1].strip().lstrip('#'), 16)
        for j in range(idx + 1, min(idx + 12, len(ins))):
            jn = ins[j]
            if jn.mnemonic == 'add':
                jp = [p.strip() for p in jn.op_str.split(',')]
                if len(jp) == 3 and jp[1] == rd and jp[2].startswith('#') and pg + int(jp[2][1:], 0) == tva:
                    lo = max(0, idx - 8)
                    hi = min(len(ins), j + 20)
                    for k in range(lo, hi):
                        print(f'  {ins[k].address:#x}: {ins[k].mnemonic} {ins[k].op_str}')
                    break
