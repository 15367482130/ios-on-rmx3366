from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

b = open('loader_logfix.efi', 'rb').read()
code = b[0x400:0x400 + 0xb018]
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
ins = list(md.disasm(code, 0xa1001000))

for name, target in (('caller1_2cb0', 0xa1002cb0), ('caller2_ae98', 0xa100ae98)):
    idx = next(k for k, x in enumerate(ins) if x.address == target)
    # walk backwards to find prologue (`stp x29, x30` or `sub sp, sp, ...` preceded by `ret`)
    start_k = max(0, idx - 250)
    for j in range(idx, start_k, -1):
        if ins[j].mnemonic == 'ret':
            start_k = j + 1
            break
    out = f'work/{name}.txt'
    with open(out, 'w') as f:
        for k in range(start_k, min(len(ins), idx + 120)):
            f.write(f'{ins[k].address:#x}: {ins[k].mnemonic} {ins[k].op_str}\n')
    print(name, 'start', hex(ins[start_k].address), 'end', hex(ins[min(len(ins)-1, idx+119)].address))
