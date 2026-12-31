import struct
from capstone import *
from dis_ufs import dis

data = open('work/dl_alioth_QcomPkg_Drivers_UFSDxe_UFSDxe.efi', 'rb').read()
out = dis(0xbdc0, 0xbf80)
print("=== 0xbd14 tail stores ===")
for line in out.splitlines():
    if 'str' in line or 'ret' in line:
        print(line)

print("\n=== xrefs to 0x19d30 (global 0xD0 ctx) ===")
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.detail = True
code = data[0x1000:0x19000]
insns = list(md.disasm(code, 0x1000))
for i, ins in enumerate(insns):
    if ins.mnemonic == 'adrp' and '#0x19000' in ins.op_str:
        r = ins.op_str.split(',')[0].strip()
        for j in range(i + 1, min(i + 10, len(insns))):
            s = insns[j]
            if s.mnemonic == 'add' and s.op_str.startswith(r + ',') and '#0xcf0' in s.op_str:
                for k in range(j + 1, min(j + 60, len(insns))):
                    sk = insns[k]
                    if '#0x40]' in sk.op_str:
                        print(f"{sk.address:06x}: {sk.mnemonic} {sk.op_str}")
                    if sk.mnemonic == 'ret':
                        break
            if s.mnemonic == 'ret':
                break
