import struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

b = open('loader_logfix.efi', 'rb').read()
code = b[0x400:0x400 + 0xb018]
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
ins = list(md.disasm(code, 0xa1001000))


def read_cstr(va):
    for base_v, rp, rs in ((0xd000, 0xb600, 0x3e00), (0x11000, 0xf400, 0x4200)):
        if base_v <= va - 0xa1000000 < base_v + rs:
            o = rp + (va - 0xa1000000 - base_v)
            return b[o:b.index(b'\0', o)].decode('latin1', 'replace')
    return f'<non-rdata {va:#x}>'


# scan linearly for pattern: mov x9, xzr; adrp x10; add x10,x10,#imm; ... cmp x9,#N; b.eq target
for k in range(len(ins) - 10):
    if ins[k].mnemonic == 'mov' and ins[k].op_str.startswith('x9,') and ins[k+1].mnemonic == 'adrp':
        rd = ins[k+1].op_str.split(',')[0].strip()
        if rd != 'x10':
            continue
        pg = int(ins[k+1].op_str.split(',')[1].strip().lstrip('#'), 16)
        add_i = ins[k+2]
        if add_i.mnemonic != 'add':
            continue
        imm = int(add_i.op_str.split('#')[1], 0)
        tva = pg + imm
        for m in range(k + 3, min(k + 10, len(ins))):
            if ins[m].mnemonic == 'cmp' and ins[m].op_str.startswith('x9, #'):
                n = int(ins[m].op_str.split('#')[1], 0)
                nxt = ins[m + 1]
                print(f'{ins[k].address:#x}: cmpN={n} target={nxt.op_str} str={read_cstr(tva)!r}')
                break
