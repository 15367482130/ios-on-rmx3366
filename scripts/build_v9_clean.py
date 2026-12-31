import os, struct, subprocess, uuid, lzma, zlib
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
W = os.path.join(BASE, 'work')
SRC_EFI = os.path.join(W, 'dl_alioth_QcomPkg_Drivers_UFSDxe_UFSDxe.efi')
PATCH_EFI = os.path.join(W, 'UFSDxe_v9.efi')
OUT_IMG = os.path.join(W, 'loader-ufs9.img')

CAVE1_VA = 0x188c0
CAVE2_VA = 0x18b00
DIAG_RVA = 0x1ba80
PART_GUID = uuid.UUID('8cf2f62c-bc9b-4821-808d-ec9ec421a1a0')


def mi(reg, val):
    v = val & 0xffffffffffffffff
    return [
        f'movz {reg}, #{v & 0xffff}',
        f'movk {reg}, #{(v >> 16) & 0xffff}, lsl #16',
        f'movk {reg}, #{(v >> 32) & 0xffff}, lsl #32',
        f'movk {reg}, #{(v >> 48) & 0xffff}, lsl #48',
    ]


def call_rva(rva):
    # requires ImageBase in x20; clobbers x16 only (caller-saved)
    return mi('x16', rva) + ['add x16, x20, x16', 'blr x16']


# ============ Cave 1 ============
# Stack: sub sp,#0x100; saved x19/x20 at sp+0x80, x21/x22 at sp+0x90, x30 at sp+0xa0
# Registers inside: x20=ImageBase, x21=DIAG, x22=target RVA (for W-LUN paths set after calls)
c1 = ['.text', '.global _start', '_start:', 'start_lbl:', 'sub sp, sp, #0x100',
      'stp x19, x20, [sp, #0x80]', 'stp x21, x22, [sp, #0x90]', 'str x30, [sp, #0xa0]']
# compute ImageBase in x20
c1 += ['adr x20, start_lbl'] + mi('x12', CAVE1_VA) + ['sub x20, x20, x12']
c1 += mi('x12', DIAG_RVA) + ['add x21, x20, x12']  # x21 = DIAG

c1 += [
    'tbnz w20, #7, wlun_check',   # note w20 already overwritten by ImageBase -> DO NOT use w20 after here!
]
# OOPS avoid reading w20 after overwrite: read LUN from saved slot FIRST
c1 = c1[:-1]
c1 += [
    'ldr w22, [sp, #0x88]',       # original w20 (LUN arg)
    'tbnz w22, #7, wlun_check',
] + mi('x22', 0x8f30) + ['b cave1_done']   # normal LUN -> target RVA 0x8f30 in x22

c1 += [
    'wlun_check:',
    'cmp w22, #0xd0',
    'b.ne ret_wlun_ctx',
    'mov x0, x19',                # x19 = ctx (saved/restored, not modified by us)
] + call_rva(0xa928) + [
    'uxtw x10, w0',
    'str x10, [x21, #0xc0]',
    'mov x0, x19',
] + call_rva(0xa328) + [
    'uxtw x10, w0',
    'str x10, [x21, #0xc8]',
    'ret_wlun_ctx:',
] + mi('x22', 0x8f00) + [
    'b cave1_done',
    'cave1_done:',
    'add x12, x20, x22',          # target runtime VA
    'ldp x19, x20, [sp, #0x80]',
    'ldp x21, x22, [sp, #0x90]',
    'ldr x30, [sp, #0xa0]',
    'add sp, sp, #0x100',
    'br x12',
]
CAVE1_ASM = '\n'.join(c1)

# ============ Cave 2 ============
# Stack: sub sp,#0x400; saved regs at sp+0x300..0x358; locals below sp+0x300
c2 = ['.text', '.global _start', '_start:', 'start_lbl:', 'sub sp, sp, #0x2c0',
      'stp x19, x20, [sp, #0x1c0]', 'stp x21, x22, [sp, #0x1d0]', 'stp x23, x24, [sp, #0x1e0]',
      'stp x25, x26, [sp, #0x1f0]', 'str x27, [sp, #0x200]', 'str x28, [sp, #0x208]', 'str x30, [sp, #0x210]']
c2 += ['adr x20, start_lbl'] + mi('x12', CAVE2_VA) + ['sub x20, x20, x12']
c2 += mi('x12', DIAG_RVA) + ['add x21, x20, x12']

# d0_ctx at RVA 0x19d30
c2 += mi('x12', 0x19d30) + [
    'add x12, x20, x12',
    'ldr x22, [x12]',
    'str x22, [x21, #0x10]',
    'cbz x22, skip_a_calls',
    'mov x0, x22',
] + call_rva(0xa928) + [
    'uxtw x10, w0',
    'str x10, [x21, #0x20]',
    'ldr x22, [x21, #0x10]',
    'mov x0, x22',
] + call_rva(0xa328) + [
    'uxtw x10, w0',
    'str x10, [x21, #0x28]',
    'b after_a_calls',
    'skip_a_calls:',
    'str xzr, [x21, #0x20]',
    'str xzr, [x21, #0x28]',
    'after_a_calls:',
]

# hc fields
c2 += mi('x12', 0x1b0c0) + [
    'add x13, x20, x12',
    'ldrb w2, [x13, #0x9a]',
    'ldrb w3, [x13, #0x89]',
    'ldrb w4, [x13, #0x88]',
    'ldrb w5, [x13, #0x94]',
    'orr x6, x2, x3, lsl #8',
    'orr x6, x6, x4, lsl #16',
    'orr x6, x6, x5, lsl #24',
    'str x6, [x21, #0x30]',
    'add x6, x13, #0xc8',
    'mov x7, xzr',
    'mov x8, xzr',
    'lu_loop:',
    'ldrb w9, [x6]',
    'lsl x9, x9, x8',
    'orr x7, x7, x9',
    'add x8, x8, #8',
    'add x6, x6, #0x14',
    'cmp x8, #64',
    'b.ne lu_loop',
    'str x7, [x21, #0x38]',
]

# CR fields: LUN0 ctx (0x19370), LUN0 Handle (0x19368), LUN1 ctx (0x19370+0x110), RPMB ctx (0x19e40)
c2 += mi('x12', 0x19370) + ['add x13, x20, x12', 'ldr x14, [x13]', 'str x14, [x21, #0x40]',
                            'ldr x14, [x13, #-8]', 'str x14, [x21, #0x48]']
c2 += mi('x12', 0x110) + ['add x14, x13, x12', 'ldr x14, [x14]', 'str x14, [x21, #0x50]']
c2 += mi('x12', 0x19e40) + ['add x12, x20, x12', 'ldr x14, [x12]', 'str x14, [x21, #0x58]']

# non-null ctx bitmask LUN0..7 -> +0x78
c2 += mi('x12', 0x19370) + ['add x13, x20, x12', 'mov x7, xzr', 'mov x8, xzr', 'cr_loop:',
                            'ldr x9, [x13]', 'cmp x9, #0', 'cset x9, ne', 'lsl x9, x9, x8', 'orr x7, x7, x9', 'add x8, x8, #1']
c2 += mi('x12', 0x110) + ['add x13, x13, x12', 'cmp x8, #8', 'b.ne cr_loop', 'str x7, [x21, #0x78]']

# GetCardInfo(0x9058) on d0_ctx into sp+0x40 (size 0xb8)
c2 += [
    'ldr x22, [x21, #0x10]',
    'cbz x22, skip_9058',
    'mov x0, x22',
    'add x1, sp, #0x40',
] + call_rva(0x9058) + [
    'sxtw x10, w0',
    'str x10, [x21, #0x60]',
    'ldrb w2, [sp, #0x42]',       # card_info+2
    'ldr w3, [sp, #0x94]',        # card_info+0x54
    'ldr w4, [sp, #0x6c]',        # card_info+0x2c
    'uxtw x3, w3',
    'uxtw x4, w4',
    'orr x6, x2, x3, lsl #8',
    'orr x6, x6, x4, lsl #40',
    'str x6, [x21, #0x68]',
    'b after_9058',
    'skip_9058:',
    'str xzr, [x21, #0x60]',
    'after_9058:',
]

# gBS -> LocateHandleBuffer BlockIo
c2 += mi('x12', 0x1a8e0) + ['add x12, x20, x12', 'ldr x23, [x12]', 'ldr x24, [x23, #0x138]']
c2 += ['mov w0, #2'] + mi('x12', 0x191a8) + [
    'add x1, x20, x12', 'mov x2, xzr', 'add x3, sp, #0x100', 'add x4, sp, #0x108',
    'str xzr, [sp, #0x100]', 'str xzr, [sp, #0x108]', 'blr x24',
    'str x0, [x21, #0x80]', 'ldr x10, [sp, #0x200]', 'str x10, [x21, #0x88]',
]

# Iterate BlockIo handles with HandleProtocol [gBS+0x98]
c2 += [
    'ldr x25, [sp, #0x108]', 'ldr x26, [sp, #0x100]', 'ldr x22, [x23, #0x98]',
] + mi('x12', 0x191a8) + [
    'add x27, x20, x12',
    'mov x28, xzr', 'mov x19, xzr',
    'str xzr, [sp, #0x210]', 'str xzr, [sp, #0x218]', 'str xzr, [sp, #0x220]',
    'cmp x25, #0', 'b.eq bio_iter_done', 'mov x24, xzr', 'bio_iter:',
    'cmp x24, x26', 'b.hs bio_iter_done', 'cmp x24, #64', 'b.hs bio_iter_done',
    'ldr x0, [x25, x24, lsl #3]', 'mov x1, x27', 'add x2, sp, #0x160',
    'str xzr, [sp, #0x160]', 'blr x22', 'cbnz x0, bio_next',
    'ldr x14, [sp, #0x160]', 'cbz x14, bio_next', 'ldr x15, [x14, #8]', 'cbz x15, bio_next',
    'add x28, x28, #1', 'ldrb w3, [x15, #5]', 'ldrb w4, [x15, #6]',
    'cbz w3, bio_next', 'cbnz w4, bio_next',
    'add x19, x19, #1', 'cmp x19, #1', 'b.ne bio_next',
    'ldr w3, [x15, #0xc]', 'uxtw x3, w3', 'str x3, [sp, #0x220]',
    'ldr x4, [x15, #0x18]', 'str x4, [sp, #0x210]',
    'ldrb w3, [x15, #4]', 'ldrb w5, [x15, #7]', 'orr x5, x3, x5, lsl #8', 'str x5, [sp, #0x218]',
    'bio_next:', 'add x24, x24, #1', 'b bio_iter', 'bio_iter_done:',
    'str x28, [x21, #0x90]', 'str x19, [x21, #0x98]',
    'ldr x10, [sp, #0x220]', 'str x10, [x21, #0xa0]',
    'ldr x10, [sp, #0x210]', 'str x10, [x21, #0xa8]',
    'ldr x10, [sp, #0x218]', 'str x10, [x21, #0xb0]',
]

# PartitionInfo LocateHandleBuffer
c2 += ['mov w0, #2'] + mi('x12', DIAG_RVA + 0x100) + [
    'add x1, x20, x12', 'mov x2, xzr', 'add x3, sp, #0x110', 'add x4, sp, #0x118',
    'str xzr, [sp, #0x110]', 'str xzr, [sp, #0x118]', 'ldr x24, [x23, #0x138]', 'blr x24',
    'str x0, [x21, #0xb8]', 'ldr x10, [sp, #0x110]', 'str x10, [x21, #0xd0]',
]

# magics, then restore & return to 0x2cbc with x0=0
c2 += mi('x12', 0x484b554653564431) + ['str x12, [x21, #0]']
c2 += mi('x12', 0x464645445f444e45) + ['str x12, [x21, #0xf0]']
# compute exit target into x12 (0x2cbc runtime)
c2 += mi('x12', 0x2cbc) + [
    'add x12, x20, x12',
    'ldp x19, x20, [sp, #0x1c0]', 'ldp x21, x22, [sp, #0x1d0]', 'ldp x23, x24, [sp, #0x1e0]',
    'ldp x25, x26, [sp, #0x1f0]', 'ldr x27, [sp, #0x200]', 'ldr x28, [sp, #0x208]', 'ldr x30, [sp, #0x210]',
    'add sp, sp, #0x2c0',
    'mov x0, xzr',
    'br x12',
]
CAVE2_ASM = '\n'.join(c2)


def run_wsl(cmd):
    r = subprocess.run(['wsl', '-d', 'Ubuntu-24.04', '--', 'bash', '-c', cmd], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f'WSL failed:\n{r.stdout}\n{r.stderr}')
    return r.stdout


def build_cave(name, asm, link_va):
    sfile = os.path.join(W, name + '.S')
    open(sfile, 'w', encoding='utf-8').write(asm + '\n')
    wbase = '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work'
    cmd = (f"clang --target=aarch64-none-elf -c {wbase}/{name}.S -o {wbase}/{name}.o && "
           f"ld.lld -m aarch64elf -nostdlib -Ttext=0x{link_va:x} -e _start --oformat=binary {wbase}/{name}.o -o {wbase}/{name}.bin")
    run_wsl(cmd)
    return open(os.path.join(W, name + '.bin'), 'rb').read()


def enc_b(addr, target):
    d = target - addr
    assert d % 4 == 0 and -(1 << 27) <= d < (1 << 27)
    return struct.pack('<I', 0x14000000 | ((d >> 2) & 0x3ffffff))


def patch_pe():
    c1 = build_cave('v9_c1', CAVE1_ASM, 0)   # link VMA=0 so internal label offsets exact; runtime branches via br/blr
    c2 = build_cave('v9_c2', CAVE2_ASM, 0)
    print('c1 size', hex(len(c1)), 'c2 size', hex(len(c2)))
    assert CAVE1_VA + len(c1) <= CAVE2_VA, 'cave1 overlaps cave2'
    assert CAVE2_VA + len(c2) <= 0x19000, 'cave2 overflows into .data'

    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    # verify disassembly at intended runtime RVAs and collect all branch targets
    c2_internal = []
    for ins in md.disasm(c2, CAVE2_VA):
        if ins.mnemonic in ('b', 'b.ne', 'b.eq', 'b.hs', 'cbz', 'cbnz'):
            t = int(ins.op_str.split(',')[-1].strip().lstrip('#'), 16)
            assert CAVE2_VA <= t < CAVE2_VA + len(c2), f'c2 external branch without label {ins.address:#x} -> {t:#x}'
    # check blr count and no bl instructions at all (we use only blr x16 / blr x24 / blr x22)
    bl_count = sum(1 for ins in md.disasm(c2, CAVE2_VA) if ins.mnemonic == 'bl')
    assert bl_count == 0, f'unexpected direct bl in c2: {bl_count}'
    assert not any(ins.mnemonic == 'bl' for ins in md.disasm(c1, CAVE1_VA))

    orig = open(SRC_EFI, 'rb').read()
    b = bytearray(orig)
    assert b[CAVE1_VA:0x19000] == b'\x00' * (0x19000 - CAVE1_VA)
    assert b[DIAG_RVA:DIAG_RVA + 0x110] == b'\x00' * 0x110

    b[0x8f28:0x8f30] = enc_b(0x8f28, CAVE1_VA) + struct.pack('<I', 0xd503201f)
    b[0x2cb8:0x2cbc] = enc_b(0x2cb8, CAVE2_VA)
    b[CAVE1_VA:CAVE1_VA + len(c1)] = c1
    b[CAVE2_VA:CAVE2_VA + len(c2)] = c2
    b[DIAG_RVA + 0x100:DIAG_RVA + 0x110] = PART_GUID.bytes_le

    allowed = [(0x8f28, 0x8f30), (0x2cb8, 0x2cbc), (CAVE1_VA, 0x19000), (DIAG_RVA, DIAG_RVA + 0x110)]
    for idx in range(len(b)):
        if b[idx] != orig[idx]:
            assert any(a <= idx < z for a, z in allowed), f'unexpected diff at {idx:#x}'

    open(PATCH_EFI, 'wb').write(b)
    print('PE patch OK, verified zero out-of-region diffs')
    return bytes(b)


def sum8(bb):
    return sum(bb) & 0xff


def align(x, a):
    return (x + a - 1) & ~(a - 1)


def mk_section(stype, payload):
    sz = 4 + len(payload)
    sec = bytes([sz & 0xFF, (sz >> 8) & 0xFF, (sz >> 16) & 0xFF, stype]) + payload
    return sec + b'\x00' * ((-len(sec)) & 3)


def mk_ffs_file(name_guid, ftype, attr, body, state=0xF8):
    name = uuid.UUID(name_guid).bytes_le
    total = 24 + len(body)
    hdr = bytearray(24)
    hdr[0:16] = name
    hdr[18] = ftype
    hdr[19] = attr
    hdr[20], hdr[21], hdr[22] = total & 0xFF, (total >> 8) & 0xFF, (total >> 16) & 0xFF
    hdr[23] = state
    hdr[17] = 0xAA
    hdr[16] = 0
    hdr[16] = (state + 0xAA - sum8(hdr)) & 0xFF
    return bytes(hdr) + body


def fv_fix_checksum(fv_bytearray):
    hlen = struct.unpack_from('<H', fv_bytearray, 0x30)[0]
    struct.pack_into('<H', fv_bytearray, 0x32, 0)
    words = struct.unpack_from('<%dH' % (hlen // 2), bytes(fv_bytearray[:hlen]))
    ck = (-sum(words)) & 0xFFFF
    struct.pack_into('<H', fv_bytearray, 0x32, ck)
    return ck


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
