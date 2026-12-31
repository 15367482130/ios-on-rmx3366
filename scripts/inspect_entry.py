import uuid, struct
from dis_ufs import data, dis, find_xref, md

print('raw strings 0x14380..0x14420:', data[0x14380:0x14420])
for a in [0x191a8, 0x191b8, 0x191c8, 0x191e8, 0x191f8, 0x19208, 0x19218, 0x19228]:
    print(f'GUID @{a:#x}: {uuid.UUID(bytes_le=data[a:a+16])}')

# find prologue of function containing 0x2700: search backwards for stp x29, x30 / sub sp
for off in range(0x2600, 0x2700, 4):
    ins = list(md.disasm(bytes(data[off:off+12]), off))
    if ins and ins[0].mnemonic in ('sub', 'stp', 'str') and ('sp' in ins[0].op_str):
        print(f'{off:#x}: {ins[0].mnemonic} {ins[0].op_str}')

# scan all bl targets in .text to find callers of candidate starts
targets = {}
code = data[0x1000:0x19000]
for ins in md.disasm(code, 0x1000):
    if ins.mnemonic == 'bl':
        t = ins.operands[0].imm
        targets.setdefault(t, []).append(ins.address)

for t in sorted(targets):
    if 0x2600 <= t <= 0x2720:
        print(f'bl target {t:#x} called from: {[hex(a) for a in targets[t]]}')
