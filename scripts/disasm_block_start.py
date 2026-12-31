import struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

P = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/loader_logfix.efi'
b = open(P, 'rb').read()
e = struct.unpack_from('<I', b, 0x3c)[0]
co = e + 4
n = struct.unpack_from('<H', b, co + 2)[0]
osz = struct.unpack_from('<H', b, co + 16)[0]
opt = co + 20
BASE = struct.unpack_from('<Q', b, opt + 24)[0]
o = opt + osz
vs, va, rs, rp = struct.unpack_from('<IIII', b, o + 8)
insns = list(Cs(CS_ARCH_ARM64, CS_MODE_ARM).disasm(b[rp:rp + rs], BASE + va))
for i in insns:
    if 0xa1009d88 <= i.address <= 0xa100a0e8:
        print(f'  {i.address:08x}: {i.bytes.hex():<8} {i.mnemonic} {i.op_str}')
