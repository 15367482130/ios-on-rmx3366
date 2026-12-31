import os, struct, subprocess, uuid, lzma, zlib, sys
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

sys.path.insert(0, r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work')
from build_v9_clean import run_wsl, sum8, align, mk_section, mk_ffs_file, fv_fix_checksum
from build_v11 import add_pe_section, emit_cache

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
W = os.path.join(BASE, 'work')
SRC_EFI = os.path.join(W, 'dl_alioth_QcomPkg_Drivers_UFSDxe_UFSDxe.efi')
PATCH_EFI = os.path.join(W, 'UFSDxe_v14.efi')
OUT_IMG = os.path.join(W, 'loader-ufs14.img')

CAVE1_VA = 0x188c0
DIAG_SEC_RVA = 0x1d000
DIAG_SEC_SIZE = 0x4000
ENTRY_RVA = 0x1d000
CB_RVA = 0x1d600
DIAG_RVA = 0x1e800
PGUID_RVA = 0x1ea00
RTB_GUID_RVA = 0x1ea10
GUARD_RVA = 0x1ea20
EVT1_RVA = 0x1ea28
EVT2_RVA = 0x1ea30
BUF_RVA = 0x20000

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
    return mi('x16', rva) + ['add x16, x20, x16', 'blr x16']


def emit_hc_flags_and_ring(base_slot):
    return mi('x12', 0x1b0c0) + ['add x13, x20, x12',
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


# ---------- Cave 1: explicit clean build, no slicing hacks ----------
# Keep caller x19 (ctx) untouched; preserve all regs used; compute ImageBase into x20 saved/restored.
c1 = ['.text', '.global _start', '_start:']
c1 += ['sub sp, sp, #0x100', 'stp x19, x20, [sp, #0x80]', 'stp x21, x22, [sp, #0x90]', 'str x30, [sp, #0xa0]',
       'adr x20, c1_lbl', 'c1_lbl:'] if False else []
# Put label ON the adr line so linked address of label is exact offset:
c1 = ['.text', '.global _start', '_start:']
c1 += ['sub sp, sp, #0x100', 'stp x19, x20, [sp, #0x80]', 'stp x21, x22, [sp, #0x90]', 'str x30, [sp, #0xa0]',
       'c1_adr:', 'adr x20, c1_adr']
# c1_adr is at offset 0x10 (4 str/sub instructions before it: sub(0), stp(4), stp(8), str(12) -> offset 16 = 0x10).
# Verify programmatically: compute offset by building with link VMA = CAVE1_VA so adrp/adr symbols resolve exact? Link at VMA=CAVE1_VA and use explicit .equ labels via linker script! Simpler: link at VMA=0, compute label offset from ELF symbol table or objdump? Avoid symbol lookup: put adr FIRST instruction before stack push!
c1 = ['.text', '.global _start', '_start:', 'start_lbl:', 'adr x20, start_lbl']
c1 += mi('x12', CAVE1_VA) + ['sub x20, x20, x12']  # x20 = ImageBase now (before saving x20? save original x20 first? original x20 not needed after W-LUN path returns to 0x8f00; but normal LUN path branches to 0x8f30 which needs original w20 LUN!)
# Save original x20 on stack FIRST is incompatible with adr-first; instead compute ImageBase into x21/x22 AFTER saving originals:
c1 = ['.text', '.global _start', '_start:',
      'sub sp, sp, #0x100', 'stp x19, x20, [sp, #0x80]', 'stp x21, x22, [sp, #0x90]', 'str x30, [sp, #0xa0]']
# compute ImageBase via PC page-agnostic adr on label at known offset: label offset = 0x10 (we know exact 4 instructions before it -> 16 bytes!)
c1 += ['c1_anchor:', 'adr x20, c1_anchor'] + mi('x12', CAVE1_VA + 0x10) + ['sub x20, x20, x12']
# verify c1_anchor offset at link time by checking capstone adr immediate target = CAVE1_VA+0x10
c1 += mi('x12', DIAG_RVA) + ['add x21, x20, x12']
c1 += ['ldr w22, [sp, #0x88]', 'tbnz w22, #7, wlun_check'] + mi('x22', 0x8f30) + ['b cave1_done']
c1 += ['wlun_check:', 'cmp w22, #0xd0', 'b.ne ret_wlun_ctx', 'mov x0, x19']
c1 += call_rva(0xa928) + ['uxtw x10, w0', 'str x10, [x21, #0x198]', 'mov x0, x19']
c1 += call_rva(0xa328) + ['uxtw x10, w0', 'str x10, [x21, #0x190]', 'ret_wlun_ctx:'] + mi('x22', 0x8f00) + [
    'b cave1_done', 'cave1_done:', 'add x12, x20, x22', 'ldp x19, x20, [sp, #0x80]',
    'ldp x21, x22, [sp, #0x90]', 'ldr x30, [sp, #0xa0]', 'add sp, sp, #0x100', 'br x12']
CAVE1_ASM = '\n'.join(c1)

# ---------- ENTRY registration (identical to proven v12 ENTRY) ----------
en = ['.text', '.global _start', '_start:', 'start_lbl:', 'adr x20, start_lbl']
en += mi('x12', ENTRY_RVA) + ['sub x20, x20, x12', 'sub sp, sp, #0x100',
    'str x19, [sp, #0x40]', 'str x21, [sp, #0x48]', 'str x22, [sp, #0x50]', 'str x30, [sp, #0x58]']
en += mi('x12', DIAG_RVA) + ['add x21, x20, x12']
en += mi('x12', 0x1a8e0) + ['add x12, x20, x12', 'ldr x22, [x12]']

en += ['mov w0, #0x200', 'mov x1, #8'] + mi('x2', CB_RVA) + ['add x2, x20, x2', 'mov x3, xzr']
en += mi('x4', RTB_GUID_RVA) + ['add x4, x20, x4'] + mi('x5', EVT1_RVA) + [
    'add x5, x20, x5', 'ldr x16, [x22, #0x170]', 'blr x16',
    'str x0, [x21, #0x1a8]',
]
en += mi('w0', 0x80000200) + ['mov x1, #8'] + mi('x2', CB_RVA) + ['add x2, x20, x2', 'mov x3, xzr']
en += mi('x4', EVT2_RVA) + [
    'add x4, x20, x4', 'ldr x16, [x22, #0x50]', 'blr x16',
    'str x0, [x21, #0x1b0]',
]
en += mi('x12', EVT2_RVA) + ['add x12, x20, x12', 'ldr x0, [x12]', 'mov x1, #2'] + mi('x2', 20000000) + [
    'ldr x16, [x22, #0x58]', 'blr x16',
    'str x0, [x21, #0x1b8]',
]
en += mi('x12', 0x2cbc) + [
    'add x12, x20, x12',
    'ldr x19, [sp, #0x40]', 'ldr x21, [sp, #0x48]', 'ldr x22, [sp, #0x50]', 'ldr x30, [sp, #0x58]',
    'add sp, sp, #0x100',
    'mov x0, xzr',
    'br x12',
]
ENTRY_ASM = '\n'.join(en)

# ---------- CALLBACK (v12's proven tests A/B/C + MMIO/UTRD/Media, NO trailing ConnectController!) ----------
cb = ['.text', '.global _start', '_start:', 'start_lbl:', 'adr x20, start_lbl']
cb += mi('x12', CB_RVA) + ['sub x20, x20, x12', 'sub sp, sp, #0x400']
cb += [
    'str x19, [sp, #0x280]', 'str x21, [sp, #0x288]', 'str x22, [sp, #0x290]', 'str x23, [sp, #0x298]',
    'str x24, [sp, #0x2a0]', 'str x25, [sp, #0x2a8]', 'str x26, [sp, #0x2b0]', 'str x27, [sp, #0x2b8]',
    'str x28, [sp, #0x2c0]', 'str x30, [sp, #0x2d0]',
]
cb += mi('x12', GUARD_RVA) + ['add x12, x20, x12', 'ldr x13, [x12]', 'cbnz x13, cb_exit', 'mov x13, #1', 'str x13, [x12]', 'dmb sy']
cb += mi('x12', DIAG_RVA) + ['add x21, x20, x12']
cb += mi('x12', 0xca11bac400000001) + ['str x12, [x21, #0x1a0]']  # slot 52 marker

cb += mi('x12', 0x19370) + [
    'add x12, x20, x12', 'ldr x13, [x12]', 'str x13, [x21, #0x10]',
    'ldr x14, [x12, #-8]', 'str x14, [x21, #0x18]',
]
cb += mi('x12', 0x19378) + ['add x12, x20, x12', 'str x12, [x21, #0x20]']

# Test A
cb += mi('x12', BUF_RVA) + ['add x22, x20, x12']
cb += mi('x10', 0xAAAAAAAAAAAAAAAA) + ['str x10, [x22]', 'str x10, [x22, #8]']
cb += emit_cache('cvac', 'x22', 'ccA')
cb += [
    'ldr x14, [x21, #0x20]', 'ldr x15, [x14, #8]', 'ldr w1, [x15]',
    'mov x2, #1', 'mov x3, #4096', 'mov x4, x22', 'mov x0, x14', 'ldr x16, [x14, #0x18]', 'blr x16',
    'str x0, [x21, #0x28]',
]
cb += emit_cache('ivac', 'x22', 'ivA')
cb += [
    'ldr x10, [x22]', 'str x10, [x21, #0x30]',
    'ldr x10, [x22, #8]', 'str x10, [x21, #0x38]',
    'ldr w2, [x22, #12]', 'ldr w3, [x22, #16]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x40]',
    'ldr x10, [x22, #72]', 'str x10, [x21, #0x48]',
]
cb += emit_hc_flags_and_ring(0x50)
cb += mi('x12', 0x1b0c0) + ['add x13, x20, x12',
    'ldr w2, [x13, #0x39c]', 'ldr w3, [x13, #0x3a0]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x80]',
    'ldr w2, [x13, #0x3a4]', 'ldr w3, [x13, #0x3a8]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x88]',
    'ldr w2, [x13, #0x3ac]', 'ldr w3, [x13, #0x3b0]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x90]',
    'ldr w2, [x13, #0x3b4]', 'uxtw x2, w2', 'str x2, [x21, #0x98]',
]

# Test B
cb += mi('x10', 0xBBBBBBBBBBBBBBBB) + ['str x10, [x22]', 'str x10, [x22, #8]']
cb += emit_cache('cvac', 'x22', 'ccB')
cb += ['ldr x13, [x21, #0x10]', 'mov x0, x13', 'mov x1, x22', 'mov x2, #1', 'mov w3, #1'] + call_rva(0x91b8)
cb += ['sxtw x10, w0', 'str x10, [x21, #0xa0]']
cb += emit_cache('ivac', 'x22', 'ivB')
cb += ['ldr x10, [x22]', 'str x10, [x21, #0xa8]', 'ldr x10, [x22, #8]', 'str x10, [x21, #0xb0]']
cb += emit_hc_flags_and_ring(0xb8)
cb += mi('x12', 0x1b0c0) + ['add x13, x20, x12', 'ldr x2, [x13, #0x3f0]', 'str x2, [x21, #0xe8]', 'ldr x2, [x13, #0x3f8]', 'str x2, [x21, #0xf0]']

# Test C TUR
cb += ['ldr x13, [x21, #0x10]', 'mov x0, x13'] + call_rva(0x9d34)
cb += ['sxtw x10, w0', 'str x10, [x21, #0xf8]']
cb += mi('x12', 0x1b0c0) + ['add x13, x20, x12', 'ldr x2, [x13, #0x3f0]', 'str x2, [x21, #0x100]', 'ldr x2, [x13, #0x3f8]', 'str x2, [x21, #0x108]']

# MMIO + UTRD + Media (pure memory loads, no blr inside)
cb += mi('x12', 0x1b0c8) + ['add x12, x20, x12', 'ldr x13, [x12]',
    'str x13, [x21, #0x110]', 'add x14, x13, #0x4000',
    'ldr w2, [x14, #0x20]', 'ldr w3, [x14, #0x24]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x118]',
    'ldr w2, [x14, #0x30]', 'ldr w3, [x14, #0x60]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x120]',
    'ldr w2, [x14, #0x50]', 'ldr w3, [x14, #0x54]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x128]',
    'ldr w2, [x14, #0x58]', 'ldr w3, [x14, #0x5c]', 'uxtw x2, w2', 'uxtw x3, w3', 'orr x6, x2, x3, lsl #32', 'str x6, [x21, #0x130]',
    'ldr w2, [x14, #0x50]', 'uxtw x2, w2', 'mov x14, x2',
]
cb += emit_cache('ivac', 'x14', 'ivUTRD')
cb += [
    'ldr x10, [x14]', 'str x10, [x21, #0x138]',
    'ldr x10, [x14, #8]', 'str x10, [x21, #0x140]',
    'ldr x10, [x14, #16]', 'str x10, [x21, #0x148]',
    'ldr x10, [x14, #32]', 'str x10, [x21, #0x150]',
    'ldr x12, [x21, #0x20]', 'ldr x12, [x12, #8]',
    'ldr x10, [x12]', 'str x10, [x21, #0x158]',
    'ldr x10, [x12, #8]', 'str x10, [x21, #0x160]',
]

# STOP HERE — no ConnectController or LocateHandleBuffer tail!
cb += mi('x12', 0x464645445f444e45) + ['str x12, [x21, #0x1f8]', 'dmb sy']
cb += mi('x12', 0x484b554653564431) + ['str x12, [x21, #0]', 'dmb sy']
cb += ['cb_exit:',
    'ldr x19, [sp, #0x280]', 'ldr x21, [sp, #0x288]', 'ldr x22, [sp, #0x290]', 'ldr x23, [sp, #0x298]',
    'ldr x24, [sp, #0x2a0]', 'ldr x25, [sp, #0x2a8]', 'ldr x26, [sp, #0x2b0]', 'ldr x27, [sp, #0x2b8]',
    'ldr x28, [sp, #0x2c0]', 'ldr x30, [sp, #0x2d0]',
    'add sp, sp, #0x400', 'ret']
CB_ASM = '\n'.join(cb)


def build_blob(name, asm):
    sfile = os.path.join(W, name + '.S')
    open(sfile, 'w', encoding='utf-8').write(asm + '\n')
    wbase = '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work'
    run_wsl(f"clang --target=aarch64-none-elf -c {wbase}/{name}.S -o {wbase}/{name}.o && "
            f"ld.lld -m aarch64elf -nostdlib -Ttext=0 -e _start --oformat=binary {wbase}/{name}.o -o {wbase}/{name}.bin")
    return open(os.path.join(W, name + '.bin'), 'rb').read()


def check_liveness_and_branches(code, base_va, name, allow_targets=None):
    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    caller_saved = {f'x{i}' for i in range(19)} | {'w' + str(i) for i in range(19)}
    clobbered = set()
    errs = []
    for ins in md.disasm(code, base_va):
        ops = ins.op_str
        if ins.mnemonic in ('b', 'b.ne', 'b.eq', 'b.hs', 'cbz', 'cbnz', 'tbnz', 'tbz'):
            t = int(ins.op_str.split(',')[-1].strip().lstrip('#'), 16)
            if not (base_va <= t < base_va + len(code)):
                errs.append(f'{name}: external branch at {ins.address:#x} -> {t:#x}')
        if ins.mnemonic == 'bl':
            errs.append(f'{name}: direct bl at {ins.address:#x}')
        # check memory base regs & explicit register sources for caller-saved clobbered
        if '[' in ops:
            inside = ops.split('[', 1)[1].split(']', 1)[0]
            for tok in inside.replace(',', ' ').split():
                if tok.startswith('x') and tok[1:].isdigit() and tok in clobbered:
                    errs.append(f'{name}: uses clobbered {tok} after blr at {ins.address:#x}: {ins.mnemonic} {ops}')
        # compute dest reg written
        dest = None
        first_op = ops.split(',')[0].strip() if ops else ''
        if ins.mnemonic not in ('str', 'strb', 'strh', 'stp', 'cmp', 'cmn', 'tst', 'dc', 'b', 'b.ne', 'b.eq', 'b.hs', 'cbz', 'cbnz', 'tbnz', 'tbz', 'ret', 'nop', 'dsb', 'dmb', 'br', 'blr'):
            if first_op.startswith(('x', 'w')) and (first_op[1:].isdigit()):
                dest = first_op
        if ins.mnemonic in ('ldr', 'ldrb', 'ldrh', 'ldrsw', 'ldur', 'ldurb', 'adr', 'mov', 'movz', 'movk', 'add', 'sub', 'orr', 'and', 'lsl', 'uxtw', 'sxtw', 'cset', 'orr', 'ubfx'):
            # dest written (movk writes only bits but doesn't clear unknown if previously unknown -> still known)
            if dest:
                base_name = dest.replace('w', 'x', 1) if dest.startswith('w') else dest
                clobbered.discard(dest)
                clobbered.discard(base_name)
        if ins.mnemonic in ('blr', 'bl'):
            clobbered = set(caller_saved)
    if errs:
        raise AssertionError('\n'.join(errs))


def patch_pe():
    c1 = build_blob('v14_c1', CAVE1_ASM)
    en = build_blob('v14_entry', ENTRY_ASM)
    cb = build_blob('v14_cb', CB_ASM)
    print('sizes: c1', hex(len(c1)), 'entry', hex(len(en)), 'cb', hex(len(cb)))
    assert CAVE1_VA + len(c1) <= 0x19000
    assert ENTRY_RVA + len(en) <= CB_RVA
    assert CB_RVA + len(cb) <= DIAG_RVA

    # verify c1 anchor offset matches CAVE1_VA + 0x10 assumption
    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    c1_adr = [i for i in md.disasm(c1, CAVE1_VA) if i.mnemonic == 'adr'][0]
    assert int(c1_adr.op_str.split('#')[1], 16) == CAVE1_VA + 0x10, c1_adr.op_str

    check_liveness_and_branches(c1, CAVE1_VA, 'c1')
    check_liveness_and_branches(en, ENTRY_RVA, 'en')
    check_liveness_and_branches(cb, CB_RVA, 'cb')
    print('ALL static liveness & branch checks PASSED')

    orig = open(SRC_EFI, 'rb').read()
    b = bytearray(add_pe_section(orig, '.diag', DIAG_SEC_RVA, DIAG_SEC_SIZE, 0xE0000020))

    nops_at = [0x8f3c, 0x8f48, 0x8f64, 0x8f70, 0x8f7c, 0x8f94, 0x8fa0, 0x8fac, 0x8fc4, 0x8fdc, 0x8fe8, 0x8ff4, 0x9008]
    for o in nops_at:
        b[o:o+4] = struct.pack('<I', 0xd503201f)
    def eb(a, t):
        d = t - a
        return struct.pack('<I', 0x14000000 | ((d >> 2) & 0x3ffffff))
    b[0x8f28:0x8f30] = eb(0x8f28, CAVE1_VA) + struct.pack('<I', 0xd503201f)
    b[0x2cb8:0x2cbc] = eb(0x2cb8, ENTRY_RVA)
    b[CAVE1_VA:CAVE1_VA + len(c1)] = c1
    b[ENTRY_RVA:ENTRY_RVA + len(en)] = en
    b[CB_RVA:CB_RVA + len(cb)] = cb
    b[PGUID_RVA:PGUID_RVA + 16] = PART_GUID.bytes_le
    b[RTB_GUID_RVA:RTB_GUID_RVA + 16] = RTB_GUID.bytes_le
    open(PATCH_EFI, 'wb').write(b)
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
