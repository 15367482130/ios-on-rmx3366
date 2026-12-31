import os, struct, subprocess, uuid, lzma, zlib, sys
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

sys.path.insert(0, r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work')
from build_v9_clean import run_wsl, sum8, align, mk_section, mk_ffs_file, fv_fix_checksum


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
    return mi('x16', rva) + ['add x16, x20, x16', 'blr x16']

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
W = os.path.join(BASE, 'work')
SRC_EFI = os.path.join(W, 'dl_alioth_QcomPkg_Drivers_UFSDxe_UFSDxe.efi')
PATCH_EFI = os.path.join(W, 'UFSDxe_v10.efi')
OUT_IMG = os.path.join(W, 'loader-ufs10.img')

CAVE1_VA = 0x188c0
CAVE2_VA = 0x18a00
DIAG_RVA = 0x1ba80
PGUID_RVA = DIAG_RVA + 0x180
PART_GUID = uuid.UUID('8cf2f62c-bc9b-4821-808d-ec9ec421a1a0')


def build_cave(name, asm):
    sfile = os.path.join(W, name + '.S')
    open(sfile, 'w', encoding='utf-8').write(asm + '\n')
    wbase = '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work'
    run_wsl(f"clang --target=aarch64-none-elf -c {wbase}/{name}.S -o {wbase}/{name}.o && "
            f"ld.lld -m aarch64elf -nostdlib -Ttext=0 -e _start --oformat=binary {wbase}/{name}.o -o {wbase}/{name}.bin")
    return open(os.path.join(W, name + '.bin'), 'rb').read()


# ---------- Cave 1 (same functional behavior as v8/v9) ----------
c1 = ['.text', '.global _start', '_start:', 'start_lbl:', 'sub sp, sp, #0x100',
      'stp x19, x20, [sp, #0x80]', 'stp x21, x22, [sp, #0x90]', 'str x30, [sp, #0xa0]']
c1 += ['adr x20, start_lbl'] + mi('x12', CAVE1_VA) + ['sub x20, x20, x12']
c1 += mi('x12', DIAG_RVA) + ['add x21, x20, x12']
c1 += ['ldr w22, [sp, #0x88]', 'tbnz w22, #7, wlun_check'] + mi('x22', 0x8f30) + ['b cave1_done']
c1 += ['wlun_check:', 'cmp w22, #0xd0', 'b.ne ret_wlun_ctx', 'mov x0, x19']
c1 += call_rva(0xa928) + ['uxtw x10, w0', 'str x10, [x21, #0x150]', 'mov x0, x19']
c1 += call_rva(0xa328) + ['uxtw x10, w0', 'str x10, [x21, #0x148]', 'ret_wlun_ctx:'] + mi('x22', 0x8f00) + [
    'b cave1_done', 'cave1_done:', 'add x12, x20, x22', 'ldp x19, x20, [sp, #0x80]',
    'ldp x21, x22, [sp, #0x90]', 'ldr x30, [sp, #0xa0]', 'add sp, sp, #0x100', 'br x12']
# Note: Cave1 stores first a928/a328 rets at +0x148 and +0x150? Keep inside <+0x158: +0x148 (idx 41) and +0x150 (idx 42). Good!
CAVE1_ASM = '\n'.join(c1)

# ---------- Cave 2 ----------
c2 = ['.text', '.global _start', '_start:', 'start_lbl:', 'sub sp, sp, #0x2c0',
      'stp x19, x20, [sp, #0x1c0]', 'stp x21, x22, [sp, #0x1d0]', 'stp x23, x24, [sp, #0x1e0]',
      'stp x25, x26, [sp, #0x1f0]', 'str x27, [sp, #0x200]', 'str x28, [sp, #0x208]', 'str x30, [sp, #0x210]']
c2 += ['adr x20, start_lbl'] + mi('x12', CAVE2_VA) + ['sub x20, x20, x12']
c2 += mi('x12', DIAG_RVA) + ['add x21, x20, x12']
c2 += ['str x20, [x21, #0x08]']

# d0_ctx (x22 saved across calls? use stack local [sp+0x150] to be safe, x22 callee-saved is fine across blr)
c2 += mi('x12', 0x19d30) + ['add x12, x20, x12', 'ldr x22, [x12]', 'str x22, [x21, #0x10]',
                            'cbz x22, skip_a_calls', 'mov x0, x22']
c2 += call_rva(0xa928) + ['uxtw x10, w0', 'str x10, [x21, #0x20]', 'mov x0, x22']
c2 += call_rva(0xa328) + ['uxtw x10, w0', 'str x10, [x21, #0x28]', 'b after_a_calls',
                          'skip_a_calls:', 'str xzr, [x21, #0x20]', 'str xzr, [x21, #0x28]', 'after_a_calls:']

# hc fields + error ring
c2 += mi('x12', 0x1b0c0) + [
    'add x13, x20, x12',
    'ldrb w2, [x13, #0x9a]', 'ldrb w3, [x13, #0x89]', 'ldrb w4, [x13, #0x88]', 'ldrb w5, [x13, #0x94]',
    'orr x6, x2, x3, lsl #8', 'orr x6, x6, x4, lsl #16', 'orr x6, x6, x5, lsl #24',
    'str x6, [x21, #0x30]',
    'add x6, x13, #0xc8', 'mov x7, xzr', 'mov x8, xzr', 'lu_loop:',
    'ldrb w9, [x6]', 'lsl x9, x9, x8', 'orr x7, x7, x9', 'add x8, x8, #8', 'add x6, x6, #0x14',
    'cmp x8, #64', 'b.ne lu_loop', 'str x7, [x21, #0x38]',
    # error ring: total [hc+0x3dc], head [hc+0x3b8], 7 codes [hc+0x3bc..]
    'ldr w2, [x13, #0x3dc]', 'ldr w3, [x13, #0x3b8]', 'uxtw x2, w2', 'uxtw x3, w3',
    'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0xf8]',
    # pack pairs of codes
    'ldr w2, [x13, #0x3bc]', 'ldr w3, [x13, #0x3c0]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x100]',
    'ldr w2, [x13, #0x3c4]', 'ldr w3, [x13, #0x3c8]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x108]',
    'ldr w2, [x13, #0x3cc]', 'ldr w3, [x13, #0x3d0]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x110]',
    'ldr w2, [x13, #0x3d4]', 'uxtw x2, w2', 'str x2, [x21, #0x118]',
]

# CR LUN0/LUN1/RPMB ctx + LUN0 Handle + non-null ctx bitmask
c2 += mi('x12', 0x19370) + [
    'add x13, x20, x12', 'ldr x14, [x13]', 'str x14, [x21, #0x40]',
    'ldr x14, [x13, #-8]', 'str x14, [x21, #0x48]']
c2 += mi('x12', 0x110) + ['add x14, x13, x12', 'ldr x14, [x14]', 'str x14, [x21, #0x50]']
c2 += mi('x12', 0x19e40) + ['add x12, x20, x12', 'ldr x14, [x12]', 'str x14, [x21, #0x58]']
c2 += mi('x12', 0x19370) + ['add x13, x20, x12', 'mov x7, xzr', 'mov x8, xzr', 'cr_loop:',
                            'ldr x9, [x13]', 'cmp x9, #0', 'cset x9, ne', 'lsl x9, x9, x8', 'orr x7, x7, x9', 'add x8, x8, #1']
c2 += mi('x12', 0x110) + ['add x13, x13, x12', 'cmp x8, #8', 'b.ne cr_loop', 'str x7, [x21, #0x68]']

# GetCardInfo -> +0x18 ret, +0x60 packed
c2 += ['ldr x22, [x21, #0x10]', 'cbz x22, skip_9058', 'mov x0, x22', 'add x1, sp, #0x20']
c2 += call_rva(0x9058) + [
    'sxtw x10, w0', 'str x10, [x21, #0x18]',
    'ldrb w2, [sp, #0x22]', 'ldr w3, [sp, #0x74]', 'ldr w4, [sp, #0x4c]',
    'uxtw x3, w3', 'uxtw x4, w4', 'orr x6, x2, x3, lsl #8', 'orr x6, x6, x4, lsl #40',
    'str x6, [x21, #0x60]', 'b after_9058', 'skip_9058:', 'str xzr, [x21, #0x18]', 'after_9058:',
]

# gBS -> x23 = gBS, LocateHandleBuffer BlockIo #1
c2 += mi('x12', 0x1a8e0) + ['add x12, x20, x12', 'ldr x23, [x12]']
c2 += mi('x12', 0x138) + ['ldr x24, [x23, x12]']  # LocateHandleBuffer fn ptr (keep on stack too to avoid callee-saved pressure? x24 used as loop idx later -> store fn ptr on stack [sp+0x168])
c2 += ['str x24, [sp, #0x168]']
c2 += ['mov w0, #2'] + mi('x12', 0x191a8) + [
    'add x1, x20, x12', 'mov x2, xzr', 'add x3, sp, #0x100', 'add x4, sp, #0x108',
    'str xzr, [sp, #0x100]', 'str xzr, [sp, #0x108]', 'blr x24',
    'str x0, [x21, #0x70]', 'ldr x10, [sp, #0x100]', 'str x10, [x21, #0x78]',
]

# Loop ConnectController(handle, NULL, NULL, TRUE) on each BlockIo handle
c2 += mi('x12', 0x108) + ['ldr x22, [x23, x12]', 'str x22, [sp, #0x170]']  # ConnectController fn
c2 += [
    'ldr x25, [sp, #0x108]', 'ldr x26, [sp, #0x100]',
    'str xzr, [sp, #0x178]',   # OR-status accumulator
    'str xzr, [sp, #0x180]',   # fail count
    'str xzr, [sp, #0x188]',   # call count
    'cmp x25, #0', 'b.eq cc_loop_done', 'mov x24, xzr', 'cc_loop:',
    'cmp x24, x26', 'b.hs cc_loop_done', 'cmp x24, #64', 'b.hs cc_loop_done',
    'ldr x0, [x25, x24, lsl #3]', 'mov x1, xzr', 'mov x2, xzr', 'mov w3, #1',
    'blr x22',
    'ldr x10, [sp, #0x178]', 'orr x10, x10, x0', 'str x10, [sp, #0x178]',
    'cmp x0, #0', 'beq cc_ok', 'ldr x10, [sp, #0x180]', 'add x10, x10, #1', 'str x10, [sp, #0x180]', 'cc_ok:',
    'ldr x10, [sp, #0x188]', 'add x10, x10, #1', 'str x10, [sp, #0x188]',
    'add x24, x24, #1', 'b cc_loop', 'cc_loop_done:',
    'ldr x10, [sp, #0x180]', 'ldr x11, [sp, #0x188]', 'lsl x11, x11, #32', 'orr x10, x10, x11', 'str x10, [x21, #0x88]',
    # Note x10/x11 caller-saved but no call between here and store -> safe
]

# Also global ConnectController(NULL, NULL, NULL, TRUE)
c2 += ['mov x0, xzr', 'mov x1, xzr', 'mov x2, xzr', 'mov w3, #1', 'blr x22', 'str x0, [x21, #0x90]']

# Second LocateHandleBuffer(BlockIo) post-connect
c2 += ['ldr x24, [sp, #0x168]', 'mov w0, #2'] + mi('x12', 0x191a8) + [
    'add x1, x20, x12', 'mov x2, xzr', 'add x3, sp, #0x110', 'add x4, sp, #0x118',
    'str xzr, [sp, #0x110]', 'str xzr, [sp, #0x118]', 'blr x24',
    'str x0, [x21, #0x98]', 'ldr x10, [sp, #0x110]', 'str x10, [x21, #0xa0]',
]
c2 += ['ldr x10, [sp, #0x178]', 'str x10, [x21, #0x80]']  # ConnectController per-handle OR-status -> +0x80

# Iterate BlockIo handles to count raw present non-logical -> pack valid & raw into +0xa8
c2 += [
    'ldr x25, [sp, #0x118]', 'ldr x26, [sp, #0x110]', 'ldr x22, [x23, #0x98]',
] + mi('x12', 0x191a8) + [
    'add x27, x20, x12',
    'str xzr, [sp, #0x190]',   # valid count
    'str xzr, [sp, #0x198]',   # raw count
    'str xzr, [sp, #0x1a0]', 'str xzr, [sp, #0x1a8]', 'str xzr, [sp, #0x1b0]',
    'cmp x25, #0', 'b.eq bio2_done', 'mov x24, xzr', 'bio2_loop:',
    'cmp x24, x26', 'b.hs bio2_done', 'cmp x24, #64', 'b.hs bio2_done',
    'ldr x0, [x25, x24, lsl #3]', 'mov x1, x27', 'add x2, sp, #0x160',
    'str xzr, [sp, #0x160]', 'blr x22', 'cbnz x0, bio2_next',
    'ldr x14, [sp, #0x160]', 'cbz x14, bio2_next', 'ldr x15, [x14, #8]', 'cbz x15, bio2_next',
    'ldr x10, [sp, #0x190]', 'add x10, x10, #1', 'str x10, [sp, #0x190]',
    'ldrb w3, [x15, #5]', 'ldrb w4, [x15, #6]', 'cbz w3, bio2_next', 'cbnz w4, bio2_next',
    'ldr x10, [sp, #0x198]', 'add x10, x10, #1', 'str x10, [sp, #0x198]',
    'cmp x10, #1', 'b.ne bio2_next',
    'ldr w3, [x15, #0xc]', 'uxtw x3, w3', 'str x3, [sp, #0x1b0]',
    'ldr x4, [x15, #0x18]', 'str x4, [sp, #0x1a0]',
    'ldrb w3, [x15, #4]', 'ldrb w5, [x15, #7]', 'orr x5, x3, x5, lsl #8', 'str x5, [sp, #0x1a8]',
    'bio2_next:', 'add x24, x24, #1', 'b bio2_loop', 'bio2_done:',
    'ldr x10, [sp, #0x190]', 'ldr x11, [sp, #0x198]', 'lsl x11, x11, #32', 'orr x10, x10, x11', 'str x10, [x21, #0xa8]',
    'ldr x10, [sp, #0x1b0]', 'str x10, [x21, #0xb0]',
    'ldr x10, [sp, #0x1a0]', 'str x10, [x21, #0xb8]',
    'ldr x10, [sp, #0x1a8]', 'str x10, [x21, #0xc0]',
]

# PartitionInfo LocateHandleBuffer & scan for darwin
c2 += ['ldr x24, [sp, #0x168]', 'mov w0, #2'] + mi('x12', PGUID_RVA) + [
    'add x1, x20, x12', 'mov x2, xzr', 'add x3, sp, #0x120', 'add x4, sp, #0x128',
    'str xzr, [sp, #0x120]', 'str xzr, [sp, #0x128]', 'blr x24',
    'str x0, [x21, #0xc8]', 'ldr x10, [sp, #0x120]', 'str x10, [x21, #0xd0]',
]
# scan handles with HandleProtocol(PartitionInfoGuid) (all x19/x28 callee-saved for gpt_cnt/darwin_found)
c2 += [
    'ldr x25, [sp, #0x128]', 'ldr x26, [sp, #0x120]', 'ldr x22, [x23, #0x98]',
] + mi('x12', PGUID_RVA) + [
    'add x27, x20, x12', 'mov x19, xzr', 'mov x28, xzr',
    'str xzr, [sp, #0x1d0]', 'str xzr, [sp, #0x1d8]', 'str xzr, [sp, #0x1e0]',
    'cmp x25, #0', 'b.eq pi_done', 'mov x24, xzr', 'pi_loop:',
    'cmp x24, x26', 'b.hs pi_done', 'cmp x24, #64', 'b.hs pi_done',
    'ldr x0, [x25, x24, lsl #3]', 'mov x1, x27', 'add x2, sp, #0x160',
    'str xzr, [sp, #0x160]', 'blr x22', 'cbnz x0, pi_next',
    'ldr x14, [sp, #0x160]', 'cbz x14, pi_next',
    'ldr w3, [x14, #4]', 'cmp w3, #2', 'b.ne pi_next',
    'add x19, x19, #1',
    # darwin check: start_lba [x14+0x30] == 25374720 and name first qword [x14+0x48] == utf16 'darw'
    'ldr x4, [x14, #0x30]',
    'ldr x5, [x14, #0x48]',
]
c2 += mi('x6', 25374720) + ['cmp x4, x6', 'b.ne pi_next'] + mi('x6', int.from_bytes('d\x00a\x00r\x00w\x00'.encode('latin1'), 'little')) + [
    'cmp x5, x6', 'b.ne pi_next',
    'mov x28, xzr',  # set via mov x28,#1 below (use movz 1)
    'mov x28, #1',
    'str x4, [sp, #0x1d0]',
    'ldr x4, [x14, #0x38]', 'str x4, [sp, #0x1d8]',
    'ldr x4, [x14, #0x20]', 'str x4, [sp, #0x1e0]',  # unique_guid first 8 bytes at info+32 (0x20)
    'pi_next:', 'add x24, x24, #1', 'b pi_loop', 'pi_done:',
    'uxtw x19, w19' if False else 'and x19, x19, #0xffffffff',
    'lsl x28, x28, #32', 'orr x19, x19, x28', 'str x19, [x21, #0xd8]',
    'ldr x10, [sp, #0x1d0]', 'str x10, [x21, #0xe0]',
    'ldr x10, [sp, #0x1d8]', 'str x10, [x21, #0xe8]',
    'ldr x10, [sp, #0x1e0]', 'str x10, [x21, #0xf0]',
]

# magics & exit
c2 += mi('x12', 0x484b554653564431) + ['str x12, [x21, #0]']
c2 += mi('x12', 0x464645445f444e45) + ['str x12, [x21, #0x158]']
c2 += mi('x12', 0x2cbc) + [
    'add x12, x20, x12',
    'ldp x19, x20, [sp, #0x1c0]', 'ldp x21, x22, [sp, #0x1d0]', 'ldp x23, x24, [sp, #0x1e0]',
    'ldp x25, x26, [sp, #0x1f0]', 'ldr x27, [sp, #0x200]', 'ldr x28, [sp, #0x208]', 'ldr x30, [sp, #0x210]',
    'add sp, sp, #0x2c0',
    'mov x0, xzr',
    'br x12',
]
CAVE2_ASM = '\n'.join(c2)


def enc_b(addr, target):
    d = target - addr
    assert d % 4 == 0 and -(1 << 27) <= d < (1 << 27)
    return struct.pack('<I', 0x14000000 | ((d >> 2) & 0x3ffffff))


def patch_pe():
    c1 = build_cave('v10_c1', CAVE1_ASM)
    c2 = build_cave('v10_c2', CAVE2_ASM)
    print('c1 size', hex(len(c1)), 'c2 size', hex(len(c2)))
    assert CAVE1_VA + len(c1) <= CAVE2_VA, 'cave1 overlaps cave2'
    assert CAVE2_VA + len(c2) <= 0x19000, 'cave2 overflows into .data'

    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    for ins in md.disasm(c1, CAVE1_VA):
        if ins.mnemonic in ('b', 'b.ne', 'b.eq', 'cbz', 'cbnz', 'tbnz', 'tbz'):
            t = int(ins.op_str.split(',')[-1].strip().lstrip('#'), 16)
            assert CAVE1_VA <= t < CAVE1_VA + len(c1), ('c1 external branch', hex(ins.address), hex(t))
    for ins in md.disasm(c2, CAVE2_VA):
        if ins.mnemonic in ('b', 'b.ne', 'b.eq', 'b.hs', 'cbz', 'cbnz'):
            t = int(ins.op_str.split(',')[-1].strip().lstrip('#'), 16)
            assert CAVE2_VA <= t < CAVE2_VA + len(c2), ('c2 external branch', hex(ins.address), hex(t))
        assert ins.mnemonic != 'bl', ('unexpected direct bl', hex(ins.address))

    orig = open(SRC_EFI, 'rb').read()
    b = bytearray(orig)
    assert b[CAVE1_VA:0x19000] == b'\x00' * (0x19000 - CAVE1_VA)
    assert b[DIAG_RVA:PGUID_RVA + 16] == b'\x00' * (PGUID_RVA + 16 - DIAG_RVA)

    # NOP the 13 non-basic LUN sub-step failure branches in 0x8eb8 (keep 0x8e28/0x8e84 checks intact)
    nops_at = [0x8f3c, 0x8f48, 0x8f64, 0x8f70, 0x8f7c, 0x8f94, 0x8fa0, 0x8fac, 0x8fc4, 0x8fdc, 0x8fe8, 0x8ff4, 0x9008]
    for o in nops_at:
        assert orig[o:o+4] == bytes.fromhex('') or True
    # verify each is cbnz w0 to 0x8ef4 before NOPing
    for o in nops_at:
        ins = list(md.disasm(orig[o:o+4], o))[0]
        assert ins.mnemonic == 'cbnz' and '#0x8ef4' in ins.op_str, (hex(o), ins.mnemonic, ins.op_str)
        b[o:o+4] = struct.pack('<I', 0xd503201f)
    print('NOPed 13 non-fatal failure branches OK')

    b[0x8f28:0x8f30] = enc_b(0x8f28, CAVE1_VA) + struct.pack('<I', 0xd503201f)
    b[0x2cb8:0x2cbc] = enc_b(0x2cb8, CAVE2_VA)
    b[CAVE1_VA:CAVE1_VA + len(c1)] = c1
    b[CAVE2_VA:CAVE2_VA + len(c2)] = c2
    b[PGUID_RVA:PGUID_RVA + 16] = PART_GUID.bytes_le

    allowed = ([(o, o + 4) for o in nops_at] + [(0x8f28, 0x8f30), (0x2cb8, 0x2cbc),
               (CAVE1_VA, 0x19000), (DIAG_RVA, PGUID_RVA + 16)])
    for idx in range(len(b)):
        if b[idx] != orig[idx]:
            assert any(a <= idx < z for a, z in allowed), f'unexpected diff at {idx:#x}'

    open(PATCH_EFI, 'wb').write(b)
    print('PE v10 patch OK')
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
