import struct, re, sys
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

b = open(r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/loader_logfix.efi', 'rb').read()
BASE = 0xA1000000
RPTR = 0x400
CODE_VA = BASE + 0x1000
CODE = b[RPTR:RPTR + 0xb200]
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
insns = list(md.disasm(CODE, CODE_VA))
D = {i.address: i for i in insns}

def find_str(s):
    pat = s.encode()
    off = b.find(pat)
    if off < 0:
        print('NOT FOUND', s); return None
    va = BASE + off - RPTR
    print(f'string {s!r} @ file {off:#x} -> VA {va:#x}')
    return va

def find_refs(va):
    # adrp Xd, page(va); add Xd, Xd, #imm
    page = va & ~0xfff
    low = va & 0xfff
    hits = []
    for i, ins in enumerate(insns):
        if ins.mnemonic == 'adrp' and ins.op_str.endswith(f'#0x{page:x}') or (ins.mnemonic == 'adrp' and f'#0x{page:x}' in ins.op_str):
            reg = ins.op_str.split(',')[0]
            for j in range(i+1, min(i+8, len(insns))):
                q = insns[j]
                if q.mnemonic == 'add' and q.op_str.startswith(reg + ',') and f'#0x{low:x}' in q.op_str:
                    hits.append((ins.address, q.address))
                    break
    for a, c in hits:
        print(f'  ref adrp@{a:#x} add@{c:#x}')
    return hits

def show(lo, hi):
    for i in insns:
        if lo <= i.address <= hi:
            print(f'  {i.address:08x}: {i.bytes.hex():<8} {i.mnemonic} {i.op_str}')

for s in ['ufs: no partition information: the block service is off',
          'ufs: no partition information in this UEFI',
          'ufs: darwin: no write will be served: %s',
          'ufs: block service: %d partitions and %d units']:
    va = find_str(s)
    if va: find_refs(va)
