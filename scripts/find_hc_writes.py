import struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

data = open('work/dl_alioth_QcomPkg_Drivers_UFSDxe_UFSDxe.efi', 'rb').read()
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.detail = True

# linear sweep may desync; do simple per-function-window disassembly at every 4-byte word via capstone single instruction
for off in range(0x1000, 0x19000, 4):
    ins = list(md.disasm(data[off:off+4], off))
    if not ins:
        continue
    i = ins[0]
    if i.mnemonic in ('str', 'strb', 'strh', 'stp'):
        # look for #0x9a, #0xc8, #0xca, #0xcc, #0x98, #0xac
        op = i.op_str
        for tag in ('#0x9a]', '#0x98]', '#0xc8]', '#0xac]', '#0x4b]', '#0x4a]'):
            if tag in op:
                print(f'{off:#06x}: {i.mnemonic} {op}')
