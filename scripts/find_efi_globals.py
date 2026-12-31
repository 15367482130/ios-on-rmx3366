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
secs = {}
for i in range(n):
    o = opt + osz + i * 40
    nm = b[o:o + 8].rstrip(b'\0').decode()
    vs, va, rs, rp = struct.unpack_from('<IIII', b, o + 8)
    secs[nm] = (va, vs, rp, rs)

txt = secs['.text']
insns = list(Cs(CS_ARCH_ARM64, CS_MODE_ARM).disasm(
    b[txt[2]:txt[2] + txt[3]], BASE + txt[0]))
D = {i.address: i for i in insns}

# All adrp + add/ldr/str pairs into .data region
data_lo = BASE + secs['.data'][0]
data_hi = data_lo + secs['.data'][1]
refs = {}
for i, ins in enumerate(insns):
    if ins.mnemonic != 'adrp' or '#' not in ins.op_str:
        continue
    try:
        page = int(ins.op_str.split('#')[1], 0)
    except ValueError:
        continue
    if not (data_lo - 0x1000 <= page <= data_hi):
        continue
    reg = ins.op_str.split(',')[0]
    for j in range(i + 1, min(i + 8, len(insns))):
        q = insns[j]
        if q.mnemonic == 'add' and q.op_str.startswith(reg + ',') and '#' in q.op_str:
            try:
                va = page + int(q.op_str.split('#')[-1], 0)
            except ValueError:
                continue
            if data_lo <= va < data_hi:
                refs.setdefault(va, []).append((hex(ins.address), 'add', q.op_str))
            break
        if q.mnemonic in ('ldr', 'str', 'ldrb', 'strb', 'ldp', 'stp') and ('[' + reg) in q.op_str:
            break

print('data refs count', len(refs))
# print cluster summary by 0x100 page
pages = {}
for va, lst in refs.items():
    pages.setdefault(va & ~0xff, []).append((va, lst))
for pg in sorted(pages):
    if len(pages[pg]) >= 2:
        print(f'page {pg:#x}: {len(pages[pg])} refs -> {[hex(v) for v,_ in pages[pg]][:12]}')

# show block_start prologue around 0xa1008e00..0xa1008f40
print('=== prologue 0xa1008d80..0xa1008f00 ===')
for i in insns:
    if 0xa1008d80 <= i.address <= 0xa1008f00:
        print(f'  {i.address:08x}: {i.bytes.hex():<8} {i.mnemonic} {i.op_str}')
