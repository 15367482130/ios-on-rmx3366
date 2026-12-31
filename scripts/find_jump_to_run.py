from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

b = open('loader_logfix.efi', 'rb').read()
code = b[0x400:0x400 + 0xb018]
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
ins = list(md.disasm(code, 0xa1001000))

for i in ins:
    if i.mnemonic in ('b', 'b.eq', 'b.ne', 'b.lo', 'b.hs', 'b.lt', 'b.ge', 'b.le', 'b.gt', 'cbz', 'cbnz'):
        op = i.op_str.split(',')[-1].strip().lstrip('#')
        try:
            tgt = int(op, 16)
        except Exception:
            continue
        if 0xa1007a80 <= tgt <= 0xa1007ab4:
            print(f'{i.address:#x}: {i.mnemonic} {i.op_str}  -> target {tgt:#x}')
            idx = next(k for k, x in enumerate(ins) if x.address == i.address)
            for j in range(max(0, idx - 10), idx + 1):
                print(f'    {ins[j].address:#x}: {ins[j].mnemonic} {ins[j].op_str}')
