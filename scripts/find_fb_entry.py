from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

b = open('loader_logfix.efi', 'rb').read()
code = b[0x400:0x400 + 0xb018]
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
ins = list(md.disasm(code, 0xa1001000))

for k, i in enumerate(ins):
    if i.mnemonic == 'sub' and i.op_str.startswith('sp, sp, #0x90'):
        # print candidate entry and following 40 ins
        print(f'=== candidate sub sp,#0x90 at {i.address:#x} ===')
        for j in range(k, min(len(ins), k + 55)):
            print(f'  {ins[j].address:#x}: {ins[j].mnemonic} {ins[j].op_str}')

# Also print 60 instructions before 0xa1007aac (the oem run body we found)
idx = next(k for k, i in enumerate(ins) if i.address == 0xa1007a60)
print('=== around 0xa1007a60..0xa1007ac0 ===')
for j in range(idx, idx + 30):
    print(f'  {ins[j].address:#x}: {ins[j].mnemonic} {ins[j].op_str}')
