import struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

data = open('work/dl_alioth_QcomPkg_Drivers_UFSDxe_UFSDxe.efi', 'rb').read()
# .data: va=rp=0x19000, size 0x3000 (0x19000..0x1c000)
# Find zero runs >= 0x100 in .data
runs = []
i = 0x19000
while i < 0x1c000:
    if data[i:i+8] == b'\x00' * 8:
        j = i
        while j < 0x1c000 and data[j:j+8] == b'\x00' * 8:
            j += 8
        if j - i >= 0x100:
            runs.append((i, j))
        i = j
    else:
        i += 8
print('zero runs >=0x100 in .data:', [(hex(a), hex(b), hex(b-a)) for a, b in runs])

# Collect all adrp+add and adrp+ldr/str absolute addresses referenced in .text
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.detail = True
refs = []
for off in range(0x1000, 0x19000, 4):
    ins = list(md.disasm(data[off:off+4], off))
    if not ins:
        continue
    i = ins[0]
    if i.mnemonic == 'adrp':
        parts = i.op_str.split(',')
        page = int(parts[1].strip().lstrip('#'), 16)
        # check next 3 instructions for add/ldr/str using same reg
        for noff in range(off + 4, min(off + 20, 0x19000), 4):
            nins = list(md.disasm(data[noff:noff+4], noff))
            if not nins:
                break
            ni = nins[0]
            if ni.mnemonic == 'add' and ni.op_str.startswith(parts[0].strip() + ', ' + parts[0].strip() + ', #'):
                try:
                    imm = int(ni.op_str.split('#')[1], 16)
                    refs.append(page + imm)
                except Exception:
                    pass
            # also ldr x?, [x?, #off] with base reg == adrp reg
            if '[' in ni.op_str and parts[0].strip() + ',' in ni.op_str.replace('[', ''):
                pass

for a, b in runs:
    hit = [r for r in refs if a <= r < b or a - 8 <= r <= b]
    print(f'run [{a:#x}, {b:#x}) len {b-a:#x}: adrp+add refs inside = {[hex(h) for h in hit]}')
