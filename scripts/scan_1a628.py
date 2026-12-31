from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

data = open('work/dl_alioth_QcomPkg_Drivers_UFSDxe_UFSDxe.efi', 'rb').read()
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)

for off in range(0x1000, 0x19000, 4):
    ins = list(md.disasm(data[off:off + 4], off))
    if not ins:
        continue
    i = ins[0]
    if i.mnemonic == 'adrp' and '#0x1a000' in i.op_str:
        r = i.op_str.split(',')[0].strip()
        for noff in range(off + 4, off + 24, 4):
            ni = list(md.disasm(data[noff:noff + 4], noff))
            if not ni:
                break
            ni = ni[0]
            if ni.mnemonic == 'add' and '#0x600' in ni.op_str and r in ni.op_str:
                for moff in range(noff + 4, min(noff + 40, 0x19000), 4):
                    mli = list(md.disasm(data[moff:moff + 4], moff))
                    if not mli:
                        break
                    mi = mli[0]
                    if '#0x28]' in mi.op_str and mi.mnemonic.startswith('str'):
                        print(f'str to [base+0x600+0x28] at {moff:#x}: {mi.mnemonic} {mi.op_str}')
            if ni.mnemonic in ('ret',) or ni.mnemonic == 'b':
                break

print('--- check gBS CreateEventEx offset via efi.h struct math ---')
# verify create_event_ex offset = 0x170 by counting fields from loader.c efi.h (done: locate_handle_buffer=0x138 -> create_event_ex=0x170)
