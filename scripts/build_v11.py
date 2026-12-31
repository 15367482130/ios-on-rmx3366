import os, struct, subprocess, uuid, lzma, zlib, sys
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

sys.path.insert(0, r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work')
from build_v9_clean import run_wsl, sum8, align, mk_section, mk_ffs_file, fv_fix_checksum

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
W = os.path.join(BASE, 'work')
SRC_EFI = os.path.join(W, 'dl_alioth_QcomPkg_Drivers_UFSDxe_UFSDxe.efi')
PATCH_EFI = os.path.join(W, 'UFSDxe_v11.efi')
OUT_IMG = os.path.join(W, 'loader-ufs11.img')

CAVE1_VA = 0x188c0              # existing small code hook cave for LUN context skip logic (v10 Cave1 logic)
DIAG_SEC_RVA = 0x1d000          # new PE section .diag RVA (also file offset)
DIAG_SEC_SIZE = 0x4000          # 0x1d000 .. 0x21000
CAVE2_VA = DIAG_SEC_RVA         # v11 epilogue entry code at start of .diag
DIAG_RVA = 0x1d800              # DIAG array (64 qwords = 0x200 bytes)
PGUID_RVA = 0x1dc00             # PartitionInfo GUID
BUF_RVA = 0x20000               # 4KB DMA buffer page (0x20000..0x21000)

PART_GUID = uuid.UUID('8cf2f62c-bc9b-4821-808d-ec9ec421a1a0')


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
    # ImageBase in x20; clobbers x16 only
    return mi('x16', rva) + ['add x16, x20, x16', 'blr x16']


def cache_clean_lines(base_reg, label):
    # clean 4KB (64 lines of 64B) via dc cvac, preserving regs
    return [
        f'mov x9, xzr', f'{label}_cc_loop:',
        'dc cvac, ' + base_reg if False else '',
    ]


def cache_loop(op, reg, tag):
    # op = 'cvac' or 'ivac' ; reg = base register holding 4KB-aligned VA (not modified)
    return [
        'mov x9, xzr',
        f'{tag}_loop:',
        f'{op} {reg}_PLUS_X9_PLACEHOLDER'.replace(f'{reg}_PLUS_X9_PLACEHOLDER', f'{reg}, x9') if False else f'add x10, {reg}, x9\n{op} x10\n',
        'add x9, x9, #64',
        'cmp x9, #4096',
        f'b.ne {tag}_loop',
        'dsb sy',
    ]


def emit_cache(op, reg, tag):
    mnemonic = 'dc cvac, x10' if op == 'cvac' else 'dc ivac, x10'
    return [
        'mov x9, xzr',
        f'.L{tag}_loop:',
        f'add x10, {reg}, x9',
        mnemonic,
        'add x9, x9, #64',
        'cmp x9, #4096',
        f'b.ne .L{tag}_loop',
        'dsb sy',
        'dmb sy',
    ]


# ================= Cave 1 (v10 functional W-LUN handling, compact mi) =================
c1 = ['.text', '.global _start', '_start:', 'start_lbl:', 'sub sp, sp, #0x100',
      'stp x19, x20, [sp, #0x80]', 'stp x21, x22, [sp, #0x90]', 'str x30, [sp, #0xa0]']
c1 += ['adr x20, start_lbl'] + mi('x12', CAVE1_VA) + ['sub x20, x20, x12']
c1 += mi('x12', DIAG_RVA) + ['add x21, x20, x12']
c1 += ['ldr w22, [sp, #0x88]', 'tbnz w22, #7, wlun_check'] + mi('x22', 0x8f30) + ['b cave1_done']
# In v11 skip Cave1 descriptor pre-calls into DIAG area? DIAG is in .diag section now (writable), addresses computed via ImageBase+DIAG_RVA in x21 -> still valid! Keep storing first a928/a328 rets to DIAG +0x148/+0x150 if slots free? Use slots 50/51 (offsets 0x190/0x198).
c1 += ['wlun_check:', 'cmp w22, #0xd0', 'b.ne ret_wlun_ctx', 'mov x0, x19']
c1 += call_rva(0xa928) + ['uxtw x10, w0', 'str x10, [x21, #0x198]', 'mov x0, x19']
c1 += call_rva(0xa328) + ['uxtw x10, w0', 'str x10, [x21, #0x190]', 'ret_wlun_ctx:'] + mi('x22', 0x8f00) + [
    'b cave1_done', 'cave1_done:', 'add x12, x20, x22', 'ldp x19, x20, [sp, #0x80]',
    'ldp x21, x22, [sp, #0x90]', 'ldr x30, [sp, #0xa0]', 'add sp, sp, #0x100', 'br x12']
CAVE1_ASM = '\n'.join(c1)

# ================= Cave 2 (in new .diag section) =================
# Entered from 0x2cb8 via b CAVE2_VA; returns to 0x2cbc with x0=0 and sp restored.
# Stack: sub sp, sp, #0x400 -> locals in sp+0..0x2ff only. Persistent ptrs in x20(ImageBase), x21(DIAG) never touched by calls (callee-saved).
c2 = ['.text', '.global _start', '_start:', 'start_lbl:']
c2 += ['sub sp, sp, #0x400', 'str x30, [sp, #0x2f0]', 'str x19, [sp, #0x2e0]', 'str x21, [sp, #0x2e8]', 'str x22, [sp, #0x2d8]']
c2 += ['adr x20, start_lbl'] + mi('x12', CAVE2_VA) + ['sub x20, x20, x12']
c2 += mi('x12', DIAG_RVA) + ['add x21, x20, x12']
c2 += ['str x20, [x21, #0x08]']

# LUN0_ctx, Handle, BlockIo ptr
c2 += mi('x12', 0x19370) + [
    'add x12, x20, x12', 'ldr x13, [x12]', 'str x13, [x21, #0x10]',   # idx2 LUN0_ctx
    'ldr x14, [x12, #-8]', 'str x14, [x21, #0x18]',                   # idx3 LUN0 Handle
]
c2 += mi('x12', 0x19378) + ['add x12, x20, x12', 'str x12, [x21, #0x20]']  # idx4 BlockIo ptr

# ---- Test A: bio->read_blocks(bio, media_id, 1, 4096, buf) ----
# buf VA in x22 (callee-saved, survives blr)
c2 += mi('x12', BUF_RVA) + ['add x22, x20, x12']
# fill buf[0..15] with 0xAA sentinel, clean cache
c2 += mi('x10', 0xAAAAAAAAAAAAAAAA) + ['str x10, [x22]', 'str x10, [x22, #8]']
c2 += emit_cache('cvac', 'x22', 'ccA')
# args: x0=bio, w1=media_id, x2=1, x3=4096, x4=buf ; fn=[bio+0x18]
c2 += [
    'ldr x14, [x21, #0x20]',   # bio
    'ldr x15, [x14, #8]',      # media
    'ldr w1, [x15]',           # media_id
    'mov x2, #1',
    'mov x3, #4096',
    'mov x4, x22',
    'mov x0, x14',
    'ldr x16, [x14, #0x18]',   # read_blocks fn
    'blr x16',
    'str x0, [x21, #0x28]',    # idx5 read_blocks EFI status
]
c2 += emit_cache('ivac', 'x22', 'ivA')
c2 += [
    'ldr x10, [x22]', 'str x10, [x21, #0x30]',          # idx6 buf[0..7]
    'ldr x10, [x22, #8]', 'str x10, [x21, #0x38]',      # idx7 buf[8..15]
    'ldr w2, [x22, #12]', 'ldr w3, [x22, #16]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32',
    'str x6, [x21, #0x40]',                              # idx8 hdr_size|hdr_crc
    'ldr x10, [x22, #72]', 'str x10, [x21, #0x48]',     # idx9 entries_lba
]

# hc ptr helper macro via inline x12: hc = ImageBase + 0x1b0c0
def emit_hc_flags_and_ring(base_slot):
    # store packed hc flags at [x21, base_slot], ring total/head at base_slot+8, 7 codes in next 4 slots (total 6 slots)
    out = []
    out += mi('x12', 0x1b0c0) + ['add x13, x20, x12']
    out += [
        'ldrb w2, [x13, #0x410]', 'ldrb w3, [x13, #0x44]', 'ldrb w4, [x13, #0x45]', 'ldrb w5, [x13, #0x46]',
        'orr x6, x2, x3, lsl #8', 'orr x6, x6, x4, lsl #16', 'orr x6, x6, x5, lsl #24',
        'ldrb w7, [x13, #0x48]', 'uxtw x7, w7', 'orr x6, x6, x7, lsl #32',
        f'str x6, [x21, #{base_slot}]',
        'ldr w2, [x13, #0x3dc]', 'ldr w3, [x13, #0x3b8]', 'uxtw x2, w2', 'uxtw x3, w3',
        'orr x6, x2, x3, lsl #32', f'str x6, [x21, #{base_slot+8}]',
        'ldr w2, [x13, #0x3bc]', 'ldr w3, [x13, #0x3c0]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', f'str x6, [x21, #{base_slot+16}]',
        'ldr w2, [x13, #0x3c4]', 'ldr w3, [x13, #0x3c8]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', f'str x6, [x21, #{base_slot+24}]',
        'ldr w2, [x13, #0x3cc]', 'ldr w3, [x13, #0x3d0]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', f'str x6, [x21, #{base_slot+32}]',
        'ldr w2, [x13, #0x3d4]', 'uxtw x2, w2', f'str x2, [x21, #{base_slot+40}]',
    ]
    return out

# Test A after-state: slots idx10..15 (offsets 0x50..0x78)
c2 += emit_hc_flags_and_ring(0x50)
# saved HC error regs hc[0x39c..0x3b4] -> idx16..19 (offsets 0x80..0x98)
c2 += mi('x12', 0x1b0c0) + ['add x13, x20, x12']
c2 += [
    'ldr w2, [x13, #0x39c]', 'ldr w3, [x13, #0x3a0]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x80]',
    'ldr w2, [x13, #0x3a4]', 'ldr w3, [x13, #0x3a8]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x88]',
    'ldr w2, [x13, #0x3ac]', 'ldr w3, [x13, #0x3b0]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x90]',
    'ldr w2, [x13, #0x3b4]', 'uxtw x2, w2', 'str x2, [x21, #0x98]',
]

# ---- Test B: direct raw SCSI read 0x91b8(LUN0_ctx, buf, 1, 1) ----
c2 += mi('x10', 0xBBBBBBBBBBBBBBBB) + ['str x10, [x22]', 'str x10, [x22, #8]']
c2 += emit_cache('cvac', 'x22', 'ccB')
c2 += ['ldr x13, [x21, #0x10]', 'mov x0, x13', 'mov x1, x22', 'mov x2, #1', 'mov w3, #1'] + call_rva(0x91b8)
c2 += [
    'sxtw x10, w0', 'str x10, [x21, #0xa0]',   # idx20 raw 0x91b8 return
]
c2 += emit_cache('ivac', 'x22', 'ivB')
c2 += [
    'ldr x10, [x22]', 'str x10, [x21, #0xa8]',     # idx21 buf[0..7] after raw read
    'ldr x10, [x22, #8]', 'str x10, [x21, #0xb0]', # idx22 buf[8..15] after raw read
]
# state + ring after Test B: slots idx23..28 (offsets 0xb8..0xe0)
c2 += emit_hc_flags_and_ring(0xb8)
# Sense data 16 bytes hc[0x3f0..0x3ff] -> idx29, idx30 (offsets 0xe8, 0xf0)
c2 += mi('x12', 0x1b0c0) + [
    'add x13, x20, x12',
    'ldr x2, [x13, #0x3f0]', 'str x2, [x21, #0xe8]',
    'ldr x2, [x13, #0x3f8]', 'str x2, [x21, #0xf0]',
]

# ---- Test C: TUR 0x9d34(LUN0_ctx) -> return & sense data ----
c2 += ['ldr x13, [x21, #0x10]', 'mov x0, x13'] + call_rva(0x9d34)
c2 += ['sxtw x10, w0', 'str x10, [x21, #0xf8]']  # idx31 TUR return
c2 += mi('x12', 0x1b0c0) + [
    'add x13, x20, x12',
    'ldr x2, [x13, #0x3f0]', 'str x2, [x21, #0x100]',   # idx32 TUR sense bytes 0..7
    'ldr x2, [x13, #0x3f8]', 'str x2, [x21, #0x108]',   # idx33 TUR sense bytes 8..15
]

# ---- Controller MMIO registers & UTRD snapshot ----
# hc[8] = mmio base
c2 += mi('x12', 0x1b0c8) + ['add x12, x20, x12', 'ldr x13, [x12]']  # x13 = mmio base (hc+8)
c2 += [
    'str x13, [x21, #0x110]',  # idx34 mmio base
    'add x14, x13, #0x4000',
    'ldr w2, [x14, #0x20]', 'ldr w3, [x14, #0x24]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x118]',  # idx35 IS|IE
    'ldr w2, [x14, #0x30]', 'ldr w3, [x14, #0x60]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x120]',  # idx36 HCS|UTRLRSR
    'ldr w2, [x14, #0x50]', 'ldr w3, [x14, #0x54]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x128]',  # idx37 UTRLBA|UTRLBAU
    'ldr w2, [x14, #0x58]', 'ldr w3, [x14, #0x5c]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x130]',  # idx38 UTRLDBR|UTRLCLR
    'ldr w2, [x14, #0x50]', 'uxtw x2, w2',
    'mov x14, x2',
]
c2 += emit_cache('ivac', 'x14', 'ivUTRD')  # note cache_loop uses x9/x10 -> safe, preserves x14/x13
c2 += [
    'ldr x10, [x14]', 'str x10, [x21, #0x138]',       # idx39 UTRD0 q0
    'ldr x10, [x14, #8]', 'str x10, [x21, #0x140]',   # idx40 UTRD0 q1
    'ldr x10, [x14, #16]', 'str x10, [x21, #0x148]',  # idx41 UTRD0 q2
    'ldr x10, [x14, #32]', 'str x10, [x21, #0x150]',  # idx42 UTRD1 q0
]

# LUN0 Media fields (media_id+flags qword, block_size|io_align qword) -> idx43, idx44
c2 += [
    'ldr x12, [x21, #0x20]',   # bio
    'ldr x12, [x12, #8]',      # media*
    'ldr x10, [x12]', 'str x10, [x21, #0x158]',       # idx43
    'ldr x10, [x12, #8]', 'str x10, [x21, #0x160]',   # idx44
]

# Also call ConnectController on LUN0 UEFI Handle and record PartitionInfo handle count -> idx45, idx46, idx47
c2 += mi('x12', 0x1a8e0) + ['add x12, x20, x12', 'ldr x13, [x12]']  # gBS
c2 += mi('x12', 0x108) + ['ldr x14, [x13, x12]', 'ldr x0, [x21, #0x18]', 'mov x1, xzr', 'mov x2, xzr', 'mov w3, #1', 'blr x14', 'str x0, [x21, #0x168]']  # idx45 ConnectController(LUN0) status
# LocateHandleBuffer BlockIo count (post-read test) -> idx46 status, idx47 count
c2 += mi('x12', 0x138) + ['ldr x14, [x13, x12]', 'str x14, [sp, #0x200]', 'mov w0, #2']
c2 += mi('x12', 0x191a8) + [
    'add x1, x20, x12', 'mov x2, xzr', 'add x3, sp, #0x210', 'add x4, sp, #0x218',
    'str xzr, [sp, #0x210]', 'str xzr, [sp, #0x218]', 'ldr x14, [sp, #0x200]', 'blr x14',
    'str x0, [x21, #0x170]', 'ldr x10, [sp, #0x210]', 'str x10, [x21, #0x178]',
]
# PartitionInfo count -> idx48 status, idx49 count
c2 += mi('x12', 0x138) + ['ldr x14, [x13, x12]', 'mov w0, #2']
c2 += mi('x12', PGUID_RVA) + [
    'add x1, x20, x12', 'mov x2, xzr', 'add x3, sp, #0x220', 'add x4, sp, #0x228',
    'str xzr, [sp, #0x220]', 'str xzr, [sp, #0x228]', 'blr x14',
    'str x0, [x21, #0x180]', 'ldr x10, [sp, #0x220]', 'str x10, [x21, #0x188]',
]

# Cave1 first a928/a328 rets are at offsets 0x198 (idx51) and 0x190 (idx50) -> labels 50,51
# magics: head at idx0 (already), tail at idx63 (offset 0x1f8)
c2 += mi('x12', 0x484b554653564431) + ['str x12, [x21, #0]']
c2 += mi('x12', 0x464645445f444e45) + ['str x12, [x21, #0x1f8]']

c2 += mi('x12', 0x2cbc) + [
    'add x12, x20, x12',
    'ldr x19, [sp, #0x2e0]', 'ldr x21, [sp, #0x2e8]', 'ldr x22, [sp, #0x2d8]', 'ldr x30, [sp, #0x2f0]',
    'add sp, sp, #0x400',
    'mov x0, xzr',
    'br x12',
]
CAVE2_ASM = '\n'.join(c2)


def build_cave(name, asm):
    sfile = os.path.join(W, name + '.S')
    open(sfile, 'w', encoding='utf-8').write(asm + '\n')
    wbase = '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work'
    run_wsl(f"clang --target=aarch64-none-elf -c {wbase}/{name}.S -o {wbase}/{name}.o && "
            f"ld.lld -m aarch64elf -nostdlib -Ttext=0 -e _start --oformat=binary {wbase}/{name}.o -o {wbase}/{name}.bin")
    return open(os.path.join(W, name + '.bin'), 'rb').read()


def add_pe_section(bytearray_pe, name, rva, size, chars):
    b = bytearray(bytearray_pe)
    pe = struct.unpack_from('<I', b, 0x3c)[0]
    nsec = struct.unpack_from('<H', b, pe + 6)[0]
    opt = struct.unpack_from('<H', b, pe + 20)[0]
    sec_off = pe + 24 + opt + nsec * 40
    assert sec_off + 40 <= 0x1000, f'section header end {sec_off + 40:#x} exceeds SizeOfHeaders'
    sh = bytearray(40)
    sh[0:8] = name.encode('ascii').ljust(8, b'\0')
    struct.pack_into('<IIIIIIHHI', sh, 8, size, rva, size, rva, 0, 0, 0, 0, chars)
    b[sec_off:sec_off + 40] = sh
    struct.pack_into('<H', b, pe + 6, nsec + 1)
    struct.pack_into('<I', b, pe + 24 + 56, rva + size)  # SizeOfImage
    # ensure file length matches new raw size
    if len(b) < rva + size:
        b += b'\x00' * (rva + size - len(b))
    return bytes(b)


def enc_b(addr, target):
    d = target - addr
    assert d % 4 == 0 and -(1 << 27) <= d < (1 << 27)
    return struct.pack('<I', 0x14000000 | ((d >> 2) & 0x3ffffff))


def patch_pe():
    c1 = build_cave('v11_c1', CAVE1_ASM)
    c2 = build_cave('v11_c2', CAVE2_ASM)
    print('c1 size', hex(len(c1)), 'c2 size', hex(len(c2)))
    assert CAVE1_VA + len(c1) <= 0x19000, 'cave1 overflows .text'
    assert len(c2) < (DIAG_RVA - CAVE2_VA), 'cave2 overlaps DIAG'

    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    for ins in md.disasm(c1, CAVE1_VA):
        if ins.mnemonic in ('b', 'b.ne', 'b.eq', 'cbz', 'cbnz', 'tbnz', 'tbz'):
            t = int(ins.op_str.split(',')[-1].strip().lstrip('#'), 16)
            assert CAVE1_VA <= t < CAVE1_VA + len(c1), ('c1 branch', hex(ins.address), hex(t))
    for ins in md.disasm(c2, CAVE2_VA):
        if ins.mnemonic in ('b', 'b.ne', 'b.eq', 'b.hs', 'cbz', 'cbnz'):
            t = int(ins.op_str.split(',')[-1].strip().lstrip('#'), 16)
            assert CAVE2_VA <= t < CAVE2_VA + len(c2), ('c2 branch', hex(ins.address), hex(t))
        assert ins.mnemonic != 'bl', ('direct bl found', hex(ins.address))
        if ins.mnemonic == 'adr':
            print('c2 adr at', hex(ins.address), ins.op_str)
            assert int(ins.op_str.split('#')[1], 16) == CAVE2_VA

    orig = open(SRC_EFI, 'rb').read()
    assert len(orig) == 0x1d000
    b = bytearray(add_pe_section(orig, '.diag', DIAG_SEC_RVA, DIAG_SEC_SIZE, 0xE0000020))
    assert len(b) == 0x21000

    # functional patches (same as v10)
    nops_at = [0x8f3c, 0x8f48, 0x8f64, 0x8f70, 0x8f7c, 0x8f94, 0x8fa0, 0x8fac, 0x8fc4, 0x8fdc, 0x8fe8, 0x8ff4, 0x9008]
    for o in nops_at:
        b[o:o+4] = struct.pack('<I', 0xd503201f)
    b[0x8f28:0x8f30] = enc_b(0x8f28, CAVE1_VA) + struct.pack('<I', 0xd503201f)
    b[0x2cb8:0x2cbc] = enc_b(0x2cb8, CAVE2_VA)
    b[CAVE1_VA:CAVE1_VA + len(c1)] = c1

    # place v11 code, GUIDs in new section
    b[CAVE2_VA:CAVE2_VA + len(c2)] = c2
    b[PGUID_RVA:PGUID_RVA + 16] = PART_GUID.bytes_le

    # verify original PE .text/.data/.reloc outside our tiny hook/cave patches untouched
    allowed = ([(o, o + 4) for o in nops_at] + [(0x8f28, 0x8f30), (0x2cb8, 0x2cbc), (CAVE1_VA, CAVE1_VA + len(c1))])
    for idx in range(DIAG_SEC_RVA):
        if b[idx] != orig[idx]:
            # also PE header area (nsec/SizeOfImage/new section header) allowed in [pe_off..0x1000)
            if 0xe58 <= idx < 0x1000:
                continue
            assert any(a <= idx < z for a, z in allowed), f'unexpected diff at {idx:#x}'

    open(PATCH_EFI, 'wb').write(b)
    print('PE v11 with .diag section OK')
    return bytes(b)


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
