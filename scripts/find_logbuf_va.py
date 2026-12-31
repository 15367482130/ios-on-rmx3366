import re, struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

b = open('loader_logfix.efi', 'rb').read()
code = b[0x400:0x400 + 0xb018]
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
ins = list(md.disasm(code, 0xa1001000))

# track simple adrp+add register values linearly within linear code windows
cur = {}
for i in ins:
    a = i.address
    if i.mnemonic == 'adrp':
        ps = i.op_str.split(',')
        try:
            cur[ps[0].strip()] = int(ps[1].strip().lstrip('#'), 16)
        except Exception:
            pass
    elif i.mnemonic == 'add':
        ps = [p.strip() for p in i.op_str.split(',')]
        if len(ps) == 3 and ps[1] in cur and ps[2].startswith('#'):
            try:
                cur[ps[0]] = cur[ps[1]] + int(ps[2][1:], 0)
            except Exception:
                pass
    elif i.mnemonic in ('str', 'ldr'):
        m = re.search(r'\[(x\d+)(?:,\s*#(\d+))?\]', i.op_str)
        if m and m.group(1) in cur:
            va = cur[m.group(1)] + int(m.group(2) or 0)
            if 0xa1010000 <= va <= 0xa1300000 and (0xa1006900 <= a <= 0xa1006b00 or 0xa1008154 <= a <= 0xa1008600):
                print(f'{a:#x}: {i.mnemonic} {i.op_str}   ; target_va={va:#x}')

# also find oem run string VA and its branch
for m in re.finditer(rb'oem run\x00|oem log\x00|oem stop\x00', b):
    # rdata rp=0xb600 va=0xd000 base=0xa1000000
    va = 0xa1000000 + 0xd000 + (m.start() - 0xb600)
    name = m.group()[:-1].decode()
    print(name, 'string VA =', hex(va))
    for idx, ins_i in enumerate(ins):
        if ins_i.mnemonic != 'adrp':
            continue
        ps = ins_i.op_str.split(',')
        rd = ps[0].strip()
        pg = int(ps[1].strip().lstrip('#'), 16)
        for j in range(idx + 1, min(idx + 8, len(ins))):
            jn = ins[j]
            if jn.mnemonic == 'add':
                jp = [p.strip() for p in jn.op_str.split(',')]
                if jp[1] == rd and jp[2].startswith('#') and pg + int(jp[2][1:], 0) == va:
                    # find next b.eq
                    for k in range(j + 1, min(j + 8, len(ins))):
                        if ins[k].mnemonic == 'b.eq':
                            tgt = int(ins[k].op_str.strip().lstrip('#'), 16)
                            print(f'  matched at {ins[k].address:#x} -> handler {tgt:#x}')
                            break
                    break
