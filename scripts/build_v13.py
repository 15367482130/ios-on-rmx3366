import os, struct, subprocess, uuid, lzma, zlib, sys
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

sys.path.insert(0, r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work')
from build_v9_clean import run_wsl, sum8, align, mk_section, mk_ffs_file, fv_fix_checksum

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
W = os.path.join(BASE, 'work')
SRC_EFI = os.path.join(W, 'dl_alioth_QcomPkg_Drivers_UFSDxe_UFSDxe.efi')
PATCH_EFI = os.path.join(W, 'UFSDxe_v13.efi')
OUT_IMG = os.path.join(W, 'loader-ufs13.img')

CAVE1_VA = 0x188c0
ENTRY_VA = 0x18940
CB_VA = 0x18a80
DIAG_RVA = 0x1ba80        # .data hole proven working in v9/v10 (48+ slots fit up to 0x1bb80)
PGUID_RVA = 0x1bb80
RTB_GUID_RVA = 0x1bb90
GUARD_RVA = 0x1bba0
EVT1_RVA = 0x1bba8
EVT2_RVA = 0x1bbb0
BUF_PTR_RVA = 0x1bbb8     # holds gBS->AllocatePages buffer VA (and PA == VA in UEFI identity map)
PART_GUID = uuid.UUID('8cf2f62c-bc9b-4821-808d-ec9ec421a1a0')
RTB_GUID = uuid.UUID('7ce88fb3-4bd7-4679-87a8-a8d8dee50d2b')


def mi(reg, val):
    v = val & 0xffffffffffffffff
    chunks = [(v >> s) & 0xffff for s in (0, 16, 32, 48)]
    first = 0
    while first < 4 and chunks[first] == 0:
        first += 1
    if first == 4:
        return [f'movz {reg}, #0']
    out = [f'movz {reg}, #{chunks[first]}' + (f', lsl #{first * 16}' if first else '')]
    for i in range(first + 1, 4):
        if chunks[i] != 0:
            out.append(f'movk {reg}, #{chunks[i]}, lsl #{i * 16}')
    return out


def call_rva(rva):
    # x20 = ImageBase; clobbers x16 only
    return mi('x16', rva) + ['add x16, x20, x16', 'blr x16']


def cache_maint_ufs(reg_buf, flags, tag):
    # calls UFSDxe's own 0x13bf0(addr, 4096, flags) cache function (no raw dc instructions)
    return [f'mov x0, {reg_buf}', 'mov w1, #4096', f'mov w2, #{flags}'] + call_rva(0x13bf0)


# ---- Cave 1 (same functional logic as v10) ----
c1 = ['.text', '.global _start', '_start:', 'start_lbl:', 'sub sp, sp, #0x100',
      'stp x19, x20, [sp, #0x80]', 'stp x21, x22, [sp, #0x90]', 'str x30, [sp, #0xa0]']
c1 += ['adr x20, start_lbl'] + mi('x12', CAVE1_VA) + ['sub x20, x20, x12']
# Note: Cave1 must NOT touch DIAG at 0x1ba80 if it could overlap? Use unused DIAG slots at +0x1c0/+0x1c8? Keep DIAG slots clean: don't write Cave1 returns to DIAG in v13 (skip storing to save space & avoid overlap)
c1 = c1[:-4]
c1 += [
    'ldr w22, [sp, #0x88]', 'tbnz w22, #7, wlun_check',
] + mi('x22', 0x8f30) + ['b cave1_done'] + [
    'wlun_check:', 'cmp w22, #0xd0', 'b.ne ret_wlun_ctx', 'mov x0, x19',
] + call_rva(0xa928) + [
    'mov x0, x19',
] + call_rva(0xa328) + [
    'ret_wlun_ctx:',
] + mi('x22', 0x8f00) + [
    'b cave1_done', 'cave1_done:', 'add x12, x20, x22', 'ldp x19, x20, [sp, #0x80]',
    'ldp x21, x22, [sp, #0x90]', 'ldr x30, [sp, #0xa0]', 'add sp, sp, #0x100', 'br x12',
]
CAVE1_ASM = '\n'.join(c1)

# ---- ENTRY registration at 0x18960 (linked VMA=ENTRY_VA so adr local label offset exact? use -Ttext=0 and label at byte0) ----
en = ['.text', '.global _start', '_start:', 'start_lbl:', 'adr x20, start_lbl']
en += mi('x12', ENTRY_VA) + ['sub x20, x20, x12', 'sub sp, sp, #0x100',
    'str x21, [sp, #0x40]', 'str x22, [sp, #0x48]', 'str x30, [sp, #0x58]']
en += mi('x12', DIAG_RVA) + ['add x21, x20, x12']
en += mi('x12', 0x1a8e0) + ['add x12, x20, x12', 'ldr x22, [x12]']  # gBS in x22

# CreateEventEx ReadyToBoot
en += ['mov w0, #0x200', 'mov x1, #8'] + mi('x2', CB_VA) + ['add x2, x20, x2', 'mov x3, xzr']
en += mi('x4', RTB_GUID_RVA) + ['add x4, x20, x4'] + mi('x5', EVT1_RVA) + [
    'add x5, x20, x5', 'ldr x16, [x22, #0x170]', 'blr x16',
    'str x0, [x21, #0x1a8]',   # slot 53 CreateEventEx status
]
# CreateEvent timer fallback
en += mi('w0', 0x80000200) + ['mov x1, #8'] + mi('x2', CB_VA) + ['add x2, x20, x2', 'mov x3, xzr']
en += mi('x4', EVT2_RVA) + ['add x4, x20, x4', 'ldr x16, [x22, #0x50]', 'blr x16',
    'str x0, [x21, #0x1b0]',  # slot 54 CreateEvent status
]
en += mi('x12', EVT2_RVA) + ['add x12, x20, x12', 'ldr x0, [x12]', 'mov x1, #2'] + mi('x2', 20000000) + [
    'ldr x16, [x22, #0x58]', 'blr x16',
    'str x0, [x21, #0x1b8]',  # slot 55 SetTimer status
]
en += mi('x12', 0x2cbc) + [
    'add x12, x20, x12',
    'ldr x21, [sp, #0x40]', 'ldr x22, [sp, #0x48]', 'ldr x30, [sp, #0x58]',
    'add sp, sp, #0x100',
    'mov x0, xzr',
    'br x12',
]
ENTRY_ASM = '\n'.join(en)

# ---- CALLBACK at CB_VA (0x18a00) ----
cb = ['.text', '.global _start', '_start:', 'start_lbl:', 'adr x20, start_lbl']
cb += mi('x12', CB_VA) + ['sub x20, x20, x12', 'sub sp, sp, #0x200',
    'str x21, [sp, #0x180]', 'str x22, [sp, #0x188]', 'str x23, [sp, #0x190]', 'str x30, [sp, #0x198]']
# guard
cb += mi('x12', GUARD_RVA) + ['add x12, x20, x12', 'ldr x13, [x12]', 'cbnz x13, cb_exit', 'mov x13, #1', 'str x13, [x12]']
cb += mi('x12', DIAG_RVA) + ['add x21, x20, x12']
cb += mi('x12', 0xca11bac4c0de0001) + ['str x12, [x21, #0x1a0]']  # slot 52 callback ran marker

# LUN0 ctx & Handle
cb += mi('x12', 0x19370) + ['add x12, x20, x12', 'ldr x13, [x12]', 'str x13, [x21, #0x10]',
                            'ldr x14, [x12, #-8]', 'str x14, [x21, #0x18]']

# Allocate DMA page via gBS->AllocatePages(AllocateAnyPages=0, EfiBootServicesData=4, 1 page, &buf_ptr_slot)
cb += mi('x12', 0x1a8e0) + ['add x12, x20, x12', 'ldr x23, [x12]', 'ldr x14, [x23, #0x28]']
cb += mi('x3', BUF_PTR_RVA) + [
    'add x3, x20, x3', 'mov w0, #0', 'mov w1, #4', 'mov x2, #1', 'str xzr, [x3]', 'blr x14',
    'str x0, [sp, #0x100]',  # AllocatePages status saved on stack
]
# buf VA into x22
cb += mi('x12', BUF_PTR_RVA) + ['add x12, x20, x12', 'ldr x22, [x12]']
# store allocate status + buf VA into DIAG slots 2 (already LUN0 ctx at idx2) -> put AllocatePages status at slot 50 (+0x190), buf ptr at slot 51 (+0x198)
cb += ['ldr x10, [sp, #0x100]', 'str x10, [x21, #0x190]', 'str x22, [x21, #0x198]']

# ---- Test A: bio->read_blocks(bio, media_id, 1, 4096, buf) ----
cb += cache_maint_ufs('x22', 1, 'preA')
cb += [
    'mov x12, #0x19378',
]
cb = cb[:-1] + mi('x12', 0x19378) + [
    'add x0, x20, x12',        # x0 = bio ptr
    'ldr x15, [x0, #8]',       # media
    'ldr w1, [x15]',           # media_id
    'mov x2, #1', 'mov x3, #4096', 'mov x4, x22',
    'ldr x16, [x0, #0x18]',    # read_blocks
    'blr x16',
    'str x0, [x21, #0x28]',    # idx5 status
]
cb += cache_maint_ufs('x22', 2, 'postA')
cb += [
    'dsb sy',
    'ldr x10, [x22]', 'str x10, [x21, #0x30]',          # idx6 buf[0..7]
    'ldr x10, [x22, #8]', 'str x10, [x21, #0x38]',      # idx7 buf[8..15]
    'ldr x10, [x22, #16]', 'str x10, [x21, #0x40]',     # idx8 buf[16..23]
    'ldr x10, [x22, #72]', 'str x10, [x21, #0x48]',     # idx9 entries_lba
]
# A state & ring into slots 10..15 (offset 0x50..0x78)
cb += mi('x12', 0x1b0c0) + ['add x13, x20, x12',
    'ldrb w2, [x13, #0x410]', 'ldrb w3, [x13, #0x44]', 'ldrb w4, [x13, #0x45]', 'ldrb w5, [x13, #0x46]',
    'orr x6, x2, x3, lsl #8', 'orr x6, x6, x4, lsl #16', 'orr x6, x6, x5, lsl #24',
    'str x6, [x21, #0x50]',
    'ldr w2, [x13, #0x3dc]', 'ldr w3, [x13, #0x3b8]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x58]',
    'ldr w2, [x13, #0x3bc]', 'ldr w3, [x13, #0x3c0]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x60]',
    'ldr w2, [x13, #0x3c4]', 'ldr w3, [x13, #0x3c8]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x68]',
    'ldr w2, [x13, #0x3cc]', 'ldr w3, [x13, #0x3d0]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x70]',
    'ldr w2, [x13, #0x3d4]', 'uxtw x2, w2', 'str x2, [x21, #0x78]',
]

# Write intermediate marker in slot 60 so even if later steps fail we know A completed
cb += mi('x12', 0xa0000001) + ['str x12, [x21, #0x1e0]', 'dmb sy']

# ---- Test B: raw 0x91b8(LUN0_ctx, buf, 1, 1) ----
cb += cache_maint_ufs('x22', 1, 'preB')
cb += ['ldr x13, [x21, #0x10]', 'mov x0, x13', 'mov x1, x22', 'mov x2, #1', 'mov w3, #1'] + call_rva(0x91b8)
cb += ['sxtw x10, w0', 'str x10, [x21, #0xa0]']  # idx20 raw ret
cb += cache_maint_ufs('x22', 2, 'postB')
cb += ['dsb sy', 'ldr x10, [x22]', 'str x10, [x21, #0xa8]', 'ldr x10, [x22, #8]', 'str x10, [x21, #0xb0]']

# Sense data 16B hc[0x3f0] -> idx29,30 (0xe8,0xf0), hc[0x410] status + ring total -> idx23/24 (0xb8,0xc0)
cb += mi('x12', 0x1b0c0) + ['add x13, x20, x12',
    'ldrb w2, [x13, #0x410]', 'ldrb w3, [x13, #0x46]', 'orr x6, x2, x3, lsl #8', 'str x6, [x21, #0xb8]',
    'ldr w2, [x13, #0x3dc]', 'uxtw x2, w2', 'str x2, [x21, #0xc0]',
    'ldr x2, [x13, #0x3f0]', 'str x2, [x21, #0xe8]',
    'ldr x2, [x13, #0x3f8]', 'str x2, [x21, #0xf0]',
    'ldr w2, [x13, #0x3bc]', 'ldr w3, [x13, #0x3c0]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0xc8]',
    'ldr w2, [x13, #0x3c4]', 'ldr w3, [x13, #0x3c8]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0xd0]',
    'ldr w2, [x13, #0x3cc]', 'ldr w3, [x13, #0x3d0]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0xd8]',
    'ldr w2, [x13, #0x3d4]', 'uxtw x2, w2', 'str x2, [x21, #0xe0]',
]

# MMIO UFSHCI regs + UTRD0 (no cache op on UTRD, just dmb/dsb read)
cb += mi('x12', 0x1b0c8) + ['add x12, x20, x12', 'ldr x13, [x12]',
    'str x13, [x21, #0x110]', 'add x14, x13, #0x4000',
    'ldr w2, [x14, #0x20]', 'ldr w3, [x14, #0x24]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x118]',
    'ldr w2, [x14, #0x30]', 'ldr w3, [x14, #0x60]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x120]',
    'ldr w2, [x14, #0x50]', 'ldr w3, [x14, #0x54]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x128]',
    'ldr w2, [x14, #0x58]', 'ldr w3, [x14, #0x5c]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x130]',
    'ldr x2, [x14, #0x50]',  # 64-bit read of UTRLBA+UTRLBAU qword? use u64 at [x14,#0x50] = UTRLBA(32)|UTRLBAU(32) packed
    'uxtw x2, w2',
]
# just store UTRLBA low32 as address and read UTRD0 4 qwords via normal ldr
cb += [
    'ldr x10, [x2]', 'str x10, [x21, #0x138]',
    'ldr x10, [x2, #8]', 'str x10, [x21, #0x140]',
    'ldr x10, [x2, #16]', 'str x10, [x21, #0x148]',
    'ldr x10, [x2, #32]', 'str x10, [x21, #0x150]',
]

# counts: LocateHandleBuffer BlockIo / PartitionInfo statuses+counts (slots 45..49 area -> offsets 0x168..0x188)
cb += mi('x12', 0x1a8e0) + ['add x12, x20, x12', 'ldr x13, [x12]', 'ldr x14, [x13, #0x138]', 'str x14, [sp, #0x108]']
cb += ['mov w0, #2'] + mi('x12', 0x191a8) + [
    'add x1, x20, x12', 'mov x2, xzr', 'add x3, sp, #0x110', 'add x4, sp, #0x118',
    'str xzr, [sp, #0x110]', 'str xzr, [sp, #0x118]', 'ldr x14, [sp, #0x108]', 'blr x14',
    'str x0, [x21, #0x170]', 'ldr x10, [sp, #0x110]', 'str x10, [x21, #0x178]',
]
cb += ['mov w0, #2'] + mi('x12', PGUID_RVA) + [
    'add x1, x20, x12', 'mov x2, xzr', 'add x3, sp, #0x120', 'add x4, sp, #0x128',
    'str xzr, [sp, #0x120]', 'str xzr, [sp, #0x128]', 'ldr x14, [sp, #0x108]', 'blr x14',
    'str x0, [x21, #0x180]', 'ldr x10, [sp, #0x120]', 'str x10, [x21, #0x188]',
]

# completion marker slot 61 (+0x1e8), tail magic idx63 (+0x1f8), head magic last
cb += mi('x12', 0xd0de0002) + ['str x12, [x21, #0x1e8]']
cb += mi('x12', 0x464645445f444e45) + ['str x12, [x21, #0x1f8]', 'dmb sy']
cb += mi('x12', 0x484b554653564431) + ['str x12, [x21, #0]', 'dmb sy']
cb += ['cb_exit:',
    'ldr x21, [sp, #0x180]', 'ldr x22, [sp, #0x188]', 'ldr x23, [sp, #0x190]', 'ldr x30, [sp, #0x198]',
    'add sp, sp, #0x200',
    'ret']
CB_ASM = '\n'.join(cb)


def build_blob(name, asm):
    sfile = os.path.join(W, name + '.S')
    open(sfile, 'w', encoding='utf-8').write(asm + '\n')
    wbase = '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work'
    run_wsl(f"clang --target=aarch64-none-elf -c {wbase}/{name}.S -o {wbase}/{name}.o && "
            f"ld.lld -m aarch64elf -nostdlib -Ttext=0 -e _start --oformat=binary {wbase}/{name}.o -o {wbase}/{name}.bin")
    return open(os.path.join(W, name + '.bin'), 'rb').read()


def check_branches(code, base_va, name):
    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    for ins in md.disasm(code, base_va):
        if ins.mnemonic in ('b', 'b.ne', 'b.eq', 'b.hs', 'cbz', 'cbnz', 'tbnz', 'tbz'):
            t = int(ins.op_str.split(',')[-1].strip().lstrip('#'), 16)
            assert base_va <= t < base_va + len(code), (name, hex(ins.address), hex(t))
        assert ins.mnemonic != 'bl', (name, 'unexpected direct bl', hex(ins.address))
        assert ins.mnemonic != 'dc', (name, 'raw dc instruction found', hex(ins.address))


def patch_pe():
    c1 = build_blob('v13_c1', CAVE1_ASM)
    en = build_blob('v13_entry', ENTRY_ASM)
    cb = build_blob('v13_cb', CB_ASM)
    print('sizes: c1', hex(len(c1)), 'entry', hex(len(en)), 'cb', hex(len(cb)))
    assert CAVE1_VA + len(c1) <= ENTRY_VA, 'c1 overlaps entry'
    assert ENTRY_VA + len(en) <= CB_VA, 'entry overlaps callback'
    assert CB_VA + len(cb) <= 0x19000, f'callback overflows .text into .data: end={CB_VA+len(cb):#x}'

    check_branches(c1, CAVE1_VA, 'c1')
    check_branches(en, ENTRY_VA, 'en')
    check_branches(cb, CB_VA, 'cb')

    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    assert list(md.disasm(en[:4], ENTRY_VA))[0].mnemonic == 'adr'
    assert int(list(md.disasm(en[:4], ENTRY_VA))[0].op_str.split('#')[1], 16) == ENTRY_VA
    assert int(list(md.disasm(cb[:4], CB_VA))[0].op_str.split('#')[1], 16) == CB_VA

    orig = open(SRC_EFI, 'rb').read()
    b = bytearray(orig)
    # no new PE section -> original nsec=3, SizeOfImage unchanged
    assert b[CAVE1_VA:0x19000] == b'\x00' * (0x19000 - CAVE1_VA)
    assert b[DIAG_RVA:GUARD_RVA + 32] == b'\x00' * (GUARD_RVA + 32 - DIAG_RVA)

    nops_at = [0x8f3c, 0x8f48, 0x8f64, 0x8f70, 0x8f7c, 0x8f94, 0x8fa0, 0x8fac, 0x8fc4, 0x8fdc, 0x8fe8, 0x8ff4, 0x9008]
    for o in nops_at:
        b[o:o+4] = struct.pack('<I', 0xd503201f)
    b[0x8f28:0x8f30] = enc_b_local(0x8f28, CAVE1_VA) + struct.pack('<I', 0xd503201f)
    b[0x2cb8:0x2cbc] = enc_b_local(0x2cb8, ENTRY_VA)

    b[CAVE1_VA:CAVE1_VA + len(c1)] = c1
    b[ENTRY_VA:ENTRY_VA + len(en)] = en
    b[CB_VA:CB_VA + len(cb)] = cb
    b[PGUID_RVA:PGUID_RVA + 16] = PART_GUID.bytes_le
    b[RTB_GUID_RVA:RTB_GUID_RVA + 16] = RTB_GUID.bytes_le

    open(PATCH_EFI, 'wb').write(b)
    print('PE v13 OK (original PE structure, zero .diag section, zero raw dc instructions)')
    return bytes(b)


def enc_b_local(addr, target):
    d = target - addr
    assert d % 4 == 0 and -(1 << 27) <= d < (1 << 27)
    return struct.pack('<I', 0x14000000 | ((d >> 2) & 0x3ffffff))


def main():
    ufs = patch_pe()
    raw = bytearray(open(os.path.join(BASE, 'baseline', 'loader_payload_raw.bin'), 'rb').read())
    dtb = open(os.path.join(BASE, 'baseline', 'loader_dtb.bin'), 'rb').read()
    OUTER_OFF, OUTER_LEN = 0xB0, 0x300000
    outer = bytearray(raw[OUTER_OFF:OUTER_OFF + OUTER_LEN])
    hlen = struct.unpack_from('<H', outer, 0x30)[0]
    p1 = hlen
    f1sz = outer[p1 + 20] | outer[p1 + 21] << 8 | outer[p1 + 22] << 16
    p2 = align(p1 + f1sz, 8)
    secp = p2 + 24
    sec_sz = outer[secp] | outer[secp + 1] << 8 | outer[secp + 2] << 16
    stream = bytes(outer[secp + 24:secp + sec_sz])
    inner = bytearray(lzma.decompress(stream, format=lzma.FORMAT_ALONE))
    fv = 8
    fvlen = struct.unpack_from('<Q', inner, fv + 32)[0]
    extoff = struct.unpack_from('<H', inner, fv + 0x34)[0]
    extsz = struct.unpack_from('<I', inner, fv + extoff + 16)[0]
    p = align(fv + extoff + extsz, 8)
    last_end = p
    while p + 24 <= len(inner):
        if inner[p:p + 16] == b'\xff' * 16:
            break
        fs = inner[p + 20] | inner[p + 21] << 8 | inner[p + 22] << 16
        last_end = p + align(fs, 8)
        p = last_end

    ui = mk_section(0x15, 'UFSDxe'.encode('utf-16le') + b'\x00\x00')
    dep = mk_section(0x13, bytes.fromhex('02D0C7E5F439D2CB47AACD7F66EF76323808'))
    pe = mk_section(0x10, ufs)
    body = ui + dep + pe + b'\x00' * ((-len(ui + dep + pe)) & 3)
    ffs = mk_ffs_file('0D35CD8E-97EA-4F9A-96AF-0F0D89F76567', 0x07, 0x00, body)

    new_fv_len = align(fvlen + len(ffs) + 0x2000, 0x1000)
    new_inner = bytearray(inner[:last_end]) + ffs + b'\xff' * (8 + new_fv_len - last_end - len(ffs))
    struct.pack_into('<Q', new_inner, fv + 32, new_fv_len)
    nb, bl = struct.unpack_from('<II', new_inner, fv + 56)
    assert new_fv_len % bl == 0
    struct.pack_into('<I', new_inner, fv + 56, new_fv_len // bl)
    fv_fix_checksum(memoryview(new_inner)[fv:])

    filt = [{'id': lzma.FILTER_LZMA1, 'dict_size': 0x01000000, 'lc': 3, 'lp': 0, 'pb': 2, 'mode': lzma.MODE_NORMAL, 'nice_len': 128}]
    tmp = bytearray(lzma.compress(bytes(new_inner), format=lzma.FORMAT_ALONE, filters=filt))
    struct.pack_into('<Q', tmp, 5, len(new_inner))
    new_stream = bytes(tmp)
    assert lzma.decompress(new_stream, format=lzma.FORMAT_ALONE) == bytes(new_inner)

    new_sec_sz = 24 + len(new_stream)
    new_sec = bytes([new_sec_sz & 0xFF, (new_sec_sz >> 8) & 0xFF, (new_sec_sz >> 16) & 0xFF, 0x02])
    new_sec += bytes.fromhex('98584eee143959429d6edc7bd79403cf') + struct.pack('<HH', 0x18, 0x0001) + new_stream
    f2name = bytes(outer[p2:p2 + 16])
    f2 = bytearray(24)
    f2[0:16] = f2name
    f2[18], f2[19] = 0x0B, 0x00
    total2 = 24 + len(new_sec)
    f2[20], f2[21], f2[22], f2[23], f2[17] = total2 & 0xFF, (total2 >> 8) & 0xFF, (total2 >> 16) & 0xFF, 0xF8, 0xAA
    f2[16] = (0xF8 + 0xAA - sum8(f2)) & 0xFF
    newfile2 = bytes(f2) + new_sec
    assert p2 + total2 <= OUTER_LEN
    new_outer = bytearray(outer[:p2]) + newfile2 + b'\xff' * (OUTER_LEN - p2 - len(newfile2))
    assert sum(struct.unpack_from('<%dH' % (hlen // 2), bytes(new_outer[:hlen]))) & 0xFFFF == 0
    new_raw = bytearray(raw[:OUTER_OFF]) + new_outer + raw[OUTER_OFF + OUTER_LEN:]

    gz = zlib.compressobj(9, zlib.DEFLATED, 16 + zlib.MAX_WBITS)
    gzdata = gz.compress(bytes(new_raw)) + gz.flush()
    orig = open(os.path.join(BASE, 'baseline', 'ios-on-rmx3366-exp-v1', 'loader-logfix.img'), 'rb').read()
    hdr = bytearray(orig[:2048])
    kernel = gzdata + dtb
    struct.pack_into('<I', hdr, 8, len(kernel))
    out = hdr + kernel + b'\x00' * (align(2048 + len(kernel), 4096) - (2048 + len(kernel)))
    open(OUT_IMG, 'wb').write(out)
    print('wrote', OUT_IMG, len(out))


if __name__ == '__main__':
    main()
