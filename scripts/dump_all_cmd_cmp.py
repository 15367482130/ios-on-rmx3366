from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

b = open('loader_logfix.efi', 'rb').read()
code = b[0x400:0x400 + 0xb018]
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
ins = list(md.disasm(code, 0xa1001000))
sub = [i for i in ins if 0xa1006cd4 <= i.address <= 0xa10070e0]

def read_cstr(va):
    if 0xa100d000 <= va < 0xa1011000:
        o = 0xb600 + (va - 0xa1000000 - 0xd000)
        return b[o:b.index(b'\0', o)].decode('latin1', 'replace')
    return f'<{va:#x}>'

for k in range(len(sub) - 8):
    if sub[k].mnemonic == 'adrp':
        ps = sub[k].op_str.split(',')
        rd = ps[0].strip()
        pg = int(ps[1].strip().lstrip('#'), 16)
        for j in range(k + 1, min(k + 5, len(sub))):
            if sub[j].mnemonic == 'add':
                jp = [p.strip() for p in sub[j].op_str.split(',')]
                if len(jp) == 3 and jp[1] == rd and jp[2].startswith('#'):
                    tva = pg + int(jp[2][1:], 0)
                    # find next cmp with any counter register within 5 ins
                    for m in range(j + 1, min(j + 8, len(sub))):
                        if sub[m].mnemonic == 'cmp':
                            cr = sub[m].op_str.split(',')[0].strip()
                            if cr.startswith('x') or cr.startswith('w'):
                                imm_s = sub[m].op_str.split('#')[1] if '#' in sub[m].op_str else '?'
                                # find b.eq after cmp
                                tgt = ''
                                for t in range(m + 1, min(m + 4, len(sub))):
                                    if sub[t].mnemonic == 'b.eq':
                                        tgt = sub[t].op_str
                                        break
                                print(f'{sub[k].address:#x}: reg={cr} N={imm_s} -> {tgt} str={read_cstr(tva)!r}')
                            break
                    break
