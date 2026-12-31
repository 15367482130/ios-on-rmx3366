from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

b = open('loader_logfix.efi', 'rb').read()
code = b[0x400:0x400 + 0xb018]
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
ins = list(md.disasm(code, 0xa1001000))

ranges = [
    (0xa1007aa0, 0xa1007b5c),
    (0xa10074f0, 0xa1007560),
    (0xa10036ac, 0xa1003740),
]
for lo, hi in ranges:
    print(f'=== {lo:#x}..{hi:#x} ===')
    for i in ins:
        if lo <= i.address < hi:
            print(f'  {i.address:#x}: {i.mnemonic} {i.op_str}')
