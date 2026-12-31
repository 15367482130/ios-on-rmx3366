import re
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

b = open('loader_logfix.efi', 'rb').read()
code = b[0x400:0x400 + 0xb018]
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
ins = list(md.disasm(code, 0xa1001000))

# print full set_result disassembly first 70 instructions
started = False
cnt = 0
cur = {}
for i in ins:
    if i.address == 0xa1007f1c:
        started = True
    if started and cnt < 70:
        print(f'{i.address:#x}: {i.mnemonic} {i.op_str}')
        cnt += 1

# track adrp+add accurately per linear sequence inside compose_logs to get memcpy src (log_buf)
print('--- compose_logs 0xa1006998..0xa1006b20 add/adrp/str/ldr ---')
for i in ins:
    if 0xa1006998 <= i.address < 0xa1006b20 and i.mnemonic in ('adrp', 'add', 'ldr', 'str'):
        print(f'{i.address:#x}: {i.mnemonic} {i.op_str}')
