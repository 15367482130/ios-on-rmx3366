import struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

b = open('work/dbg_default.bin', 'rb').read()
slide = struct.unpack_from('<Q', b, 8)[0]
rt_base_va = 0xa1000000
rt = b[0x110000:0x160000]  # VA 0xa1000000..+0x50000

orig = open('loader_logfix.efi', 'rb').read()
e = struct.unpack_from('<I', orig, 0x3c)[0]
co = e + 4
n = struct.unpack_from('<H', orig, co + 2)[0]
osz = struct.unpack_from('<H', orig, co + 16)[0]
opt = co + 20
exp = bytearray(0x50000)
for i in range(n):
    o = opt + osz + i * 40
    vs, va, rs, rp = struct.unpack_from('<IIII', orig, o + 8)
    lo = max(0, va)
    hi = min(0x50000, va + rs)
    if hi > lo:
        src = rp + (lo - va)
        exp[lo:hi] = orig[src:src + (hi - lo)]

# diff only .text code section RVA 0x1000..0xc018
diffs = [i for i in range(0x1000, 0xc018) if rt[i] != exp[i]]
print('code .text diff bytes (0x1000..0xc018):', len(diffs))
for x in diffs[:40]:
    va = 0xa1000000 + x
    print(f'  VA {va:#x}: disk={exp[x]:02x} rt={rt[x]:02x}')

# check pages
for name, off in (('p_a1011000', 0x160000), ('p_a1017000', 0x161000), ('p_a1621000', 0x162000), ('p_a101f000', 0x163000)):
    pg = b[off:off + 0x1000]
    nz = sum(1 for x in pg if x)
    print(name, 'nonzero bytes:', nz)
    if name in ('p_a1011000', 'p_a1017000'):
        for o in range(0, 0x300, 8):
            v = struct.unpack_from('<Q', pg, o)[0]
            if v and (v > 0x10000):
                print(f'   +{o:#x}: {v:#x} (link VA {v - slide:#x})')

# live disassembly at fb_command 0xa1006cd4 (in rt at RVA 0x6cd4)
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
live_fc = rt[0x6cd4:0x6cd4 + 0x40]
print('live fb_command entry:')
for i in md.disasm(live_fc, 0xa1006cd4):
    print(f'  {i.address:#x}: {i.mnemonic} {i.op_str}')
