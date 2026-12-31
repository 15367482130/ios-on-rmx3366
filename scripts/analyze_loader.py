import struct, sys
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

path = sys.argv[1] if len(sys.argv) > 1 else 'loader_logfix.efi'
b = open(path, 'rb').read()
e_lfanew = struct.unpack_from('<I', b, 0x3C)[0]
assert b[e_lfanew:e_lfanew+4] == b'PE\0\0'
coff = e_lfanew + 4
nsec = struct.unpack_from('<H', b, coff + 2)[0]
opt_sz = struct.unpack_from('<H', b, coff + 16)[0]
opt = coff + 20
image_base = struct.unpack_from('<Q', b, opt + 24)[0]
size_of_image = struct.unpack_from('<I', b, opt + 56)[0]
secs = []
so = opt + opt_sz
for i in range(nsec):
    o = so + i*40
    name = b[o:o+8].rstrip(b'\0').decode('latin1')
    vsize, va, rsize, rptr = struct.unpack_from('<IIII', b, o+8)
    chars = struct.unpack_from('<I', b, o+36)[0]
    secs.append((name, va, vsize, rptr, rsize, chars))
print('ImageBase', hex(image_base), 'SizeOfImage', hex(size_of_image))
print('Sections:')
for s in secs:
    print(' ', s[0], 'VA', hex(s[1]), 'vsize', hex(s[2]), 'raw', hex(s[3]), 'rsize', hex(s[4]), 'chars', hex(s[5]))

def va_to_off(va):
    rva = va - image_base
    for name, sva, vsize, rptr, rsize, chars in secs:
        if sva <= rva < sva + max(vsize, rsize):
            return rptr + (rva - sva)
    return None

def off_to_va(off):
    for name, sva, vsize, rptr, rsize, chars in secs:
        if rptr <= off < rptr + rsize:
            return image_base + sva + (off - rptr)
    return None

needle = b'ufs: no partition information in this UEFI'
foff = b.find(needle)
print('string foff', hex(foff), 'VA', hex(off_to_va(foff)) if foff>=0 else None)

# search for ADRP/ADD computing string VA, in all executable sections
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.detail = True
target = off_to_va(foff)
cands = []
for name, sva, vsize, rptr, rsize, chars in secs:
    if not (chars & 0x20000000):  # IMAGE_SCN_MEM_EXECUTE
        continue
    code = b[rptr:rptr+rsize]
    base = image_base + sva
    insns = list(md.disasm(code, base))
    for idx, ins in enumerate(insns):
        if ins.mnemonic == 'add' and ins.op_str.startswith('x') and '#0x' in ins.op_str:
            # find preceding adrp of same reg
            reg = ins.op_str.split(',')[0]
            for j in range(idx-1, max(-1, idx-6), -1):
                p = insns[j]
                if p.mnemonic == 'adrp' and p.op_str.startswith(reg + ','):
                    adrp_va = int(p.op_str.split('#')[1], 16)
                    add_imm = int(ins.op_str.split('#')[1], 16)
                    if adrp_va + add_imm == target:
                        cands.append((name, p.address, ins.address, base-rptr))
print('references:', [(n, hex(a), hex(c)) for n,a,c,_ in cands])

for name, adrp_va, add_va, secbase in cands:
    rptr = [s[3] for s in secs if s[0]==name][0]
    start = add_va - 20*4
    end = add_va + 45*4
    code = b[rptr + (start-secbase): rptr + (end-secbase)]
    print(f'=== disasm around {hex(add_va)} ===')
    for ins in md.disasm(code, start):
        mark = ' <== STR' if ins.address == add_va else ''
        print(f'  {ins.address:08x}: {ins.bytes.hex():<8} {ins.mnemonic} {ins.op_str}{mark}')
