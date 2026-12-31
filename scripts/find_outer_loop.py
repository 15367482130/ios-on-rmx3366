from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

b = open('loader_logfix.efi', 'rb').read()
code = b[0x400:0x400 + 0xb018]
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
ins = list(md.disasm(code, 0xa1001000))

callers = []
for idx, i in enumerate(ins):
    if i.mnemonic in ('bl', 'b') and i.op_str.strip() == '#0xa1006cd4':
        callers.append(idx)
print('callers of 0xa1006cd4:', [hex(ins[k].address) for k in callers])
for k in callers:
    print('=== context around caller', hex(ins[k].address), '===')
    for j in range(max(0, k - 40), min(len(ins), k + 25)):
        print(f'  {ins[j].address:#x}: {ins[j].mnemonic} {ins[j].op_str}')

# also find xrefs to download: string 0xa100f400
tva = 0xa100f400
for idx, i in enumerate(ins):
    if i.mnemonic != 'adrp':
        continue
    ps = i.op_str.split(',')
    rd = ps[0].strip()
    pg = int(ps[1].strip().lstrip('#'), 16)
    for j in range(idx + 1, min(idx + 8, len(ins))):
        if ins[j].mnemonic == 'add':
            jp = [p.strip() for p in ins[j].op_str.split(',')]
            if jp[1] == rd and jp[2].startswith('#') and pg + int(jp[2][1:], 0) == tva:
                print('=== download: ref at', hex(ins[j].address), '===')
                for m in range(max(0, idx - 10), min(len(ins), j + 30)):
                    print(f'  {ins[m].address:#x}: {ins[m].mnemonic} {ins[m].op_str}')
                break
