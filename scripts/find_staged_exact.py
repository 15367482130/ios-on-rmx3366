import re
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

b = open('loader_logfix.efi', 'rb').read()
code = b[0x400:0x400 + 0xb018]
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
ins = list(md.disasm(code, 0xa1001000))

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
    elif i.mnemonic in ('str', 'ldr', 'stp', 'ldp'):
        m = re.search(r'\[(x\d+)(?:,\s*#([-\w]+))?\]', i.op_str)
        if m and m.group(1) in cur:
            off = int(m.group(2), 0) if m.group(2) else 0
            va = cur[m.group(1)] + off
            if (0xa1006900 <= a <= 0xa1006b20) or (0xa1008154 <= a <= 0xa1008500):
                if i.mnemonic.startswith('st') or (va >= 0xa1010000 and 'ldr' in i.mnemonic):
                    print(f'{a:#x}: {i.mnemonic} {i.op_str}   ; ea={va:#x}')
