import lzma, zlib
import os, struct, uuid, sys
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

sys.path.insert(0, r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work')
from build_v9_clean import run_wsl, sum8, align, mk_section, mk_ffs_file, fv_fix_checksum
from build_v11 import add_pe_section, emit_cache
from build_v14 import check_liveness_and_branches, mi, call_rva, emit_hc_flags_and_ring

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
W = os.path.join(BASE, 'work')
SRC_EFI = os.path.join(W, 'dl_alioth_QcomPkg_Drivers_UFSDxe_UFSDxe.efi')
PATCH_EFI = os.path.join(W, 'UFSDxe_v15.efi')
OUT_IMG = os.path.join(W, 'loader-ufs15.img')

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

# ---------- ENTRY registration (proven v12/v14) ----------
en = ['.text', '.global _start', '_start:', 'start_lbl:', 'adr x20, start_lbl']
en += mi('x12', ENTRY_RVA) + ['sub x20, x20, x12', 'sub sp, sp, #0x100',
    'str x19, [sp, #0x40]', 'str x21, [sp, #0x48]', 'str x22, [sp, #0x50]', 'str x30, [sp, #0x58]']
en += mi('x12', DIAG_RVA) + ['add x21, x20, x12']
en += mi('x12', 0x1a8e0) + ['add x12, x20, x12', 'ldr x22, [x12]']
en += ['mov w0, #0x200', 'mov x1, #8'] + mi('x2', CB_RVA) + ['add x2, x20, x2', 'mov x3, xzr']
en += mi('x4', RTB_GUID_RVA) + ['add x4, x20, x4'] + mi('x5', EVT1_RVA) + [
    'add x5, x20, x5', 'ldr x16, [x22, #0x170]', 'blr x16', 'str x0, [x21, #0x1a8]']
en += mi('w0', 0x80000200) + ['mov x1, #8'] + mi('x2', CB_RVA) + ['add x2, x20, x2', 'mov x3, xzr']
en += mi('x4', EVT2_RVA) + ['add x4, x20, x4', 'ldr x16, [x22, #0x50]', 'blr x16', 'str x0, [x21, #0x1b0]']
en += mi('x12', EVT2_RVA) + ['add x12, x20, x12', 'ldr x0, [x12]', 'mov x1, #2'] + mi('x2', 20000000) + [
    'ldr x16, [x22, #0x58]', 'blr x16', 'str x0, [x21, #0x1b8]']
en += mi('x12', 0x2cbc) + [
    'add x12, x20, x12',
    'ldr x19, [sp, #0x40]', 'ldr x21, [sp, #0x48]', 'ldr x22, [sp, #0x50]', 'ldr x30, [sp, #0x58]',
    'add sp, sp, #0x100', 'mov x0, xzr', 'br x12']
ENTRY_ASM = '\n'.join(en)

# ---------- CALLBACK: tests + clean callee-saved ConnectController loop ----------
cb = ['.text', '.global _start', '_start:', 'start_lbl:', 'adr x20, start_lbl']
cb += mi('x12', CB_RVA) + ['sub x20, x20, x12', 'sub sp, sp, #0x400']
cb += [
    'str x19, [sp, #0x280]', 'str x21, [sp, #0x288]', 'str x22, [sp, #0x290]', 'str x23, [sp, #0x298]',
    'str x24, [sp, #0x2a0]', 'str x25, [sp, #0x2a8]', 'str x26, [sp, #0x2b0]', 'str x27, [sp, #0x2b8]',
    'str x28, [sp, #0x2c0]', 'str x30, [sp, #0x2d0]',
]
cb += mi('x12', GUARD_RVA) + ['add x12, x20, x12', 'ldr x13, [x12]', 'cbnz x13, cb_exit', 'mov x13, #1', 'str x13, [x12]', 'dmb sy']
cb += mi('x12', DIAG_RVA) + ['add x21, x20, x12']
cb += mi('x12', 0xca11bac400000001) + ['str x12, [x21, #0x1a0]']
cb += mi('x12', 0x1b0c0) + ['add x12, x20, x12', 'str x12, [x21, #0x08]']  # hc ptr in idx1

# LUN0 ctx / Handle / BlockIo from CR array
cb += mi('x12', 0x19370) + [
    'add x12, x20, x12', 'ldr x13, [x12]', 'str x13, [x21, #0x10]',
    'ldr x14, [x12, #-8]', 'str x14, [x21, #0x18]',
]
cb += mi('x12', 0x19378) + ['add x12, x20, x12', 'str x12, [x21, #0x20]']

# Test A: bio->read_blocks LBA 1 into buf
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

# Test B: raw 0x91b8 read LBA 1
cb += mi('x10', 0xBBBBBBBBBBBBBBBB) + ['str x10, [x22]', 'str x10, [x22, #8]']
cb += emit_cache('cvac', 'x22', 'ccB')
cb += ['ldr x13, [x21, #0x10]', 'mov x0, x13', 'mov x1, x22', 'mov x2, #1', 'mov w3, #1'] + call_rva(0x91b8)
cb += ['sxtw x10, w0', 'str x10, [x21, #0xa0]']
cb += emit_cache('ivac', 'x22', 'ivB')
cb += ['ldr x10, [x22]', 'str x10, [x21, #0xa8]', 'ldr x10, [x22, #8]', 'str x10, [x21, #0xb0]']
cb += mi('x12', 0x1b0c0) + ['add x13, x20, x12', 'ldr x2, [x13, #0x3f0]', 'str x2, [x21, #0xe8]', 'ldr x2, [x13, #0x3f8]', 'str x2, [x21, #0xf0]']

# ConnectController on each BlockIo handle using ONLY callee-saved regs (x19,x23,x24,x25,x26,x27,x28)
# x23 = gBS, x27 = ConnectController fn, x25 = handles arr, x26 = count, x19 = index, x28 = fail/OR accum on stack
cb += mi('x12', 0x1a8e0) + ['add x12, x20, x12', 'ldr x23, [x12]']
cb += ['ldr x24, [x23, #0x138]']  # LocateHandleBuffer fn (callee-saved x24)
cb += ['mov w0, #2'] + mi('x12', 0x191a8) + [
    'add x1, x20, x12', 'mov x2, xzr', 'add x3, sp, #0x210', 'add x4, sp, #0x218',
    'str xzr, [sp, #0x210]', 'str xzr, [sp, #0x218]', 'blr x24',
    'str x0, [x21, #0x170]', 'ldr x10, [sp, #0x210]', 'str x10, [x21, #0x178]',
]
cb += mi('x12', 0x108) + ['ldr x27, [x23, x12]']
cb += [
    'ldr x25, [sp, #0x218]', 'ldr x26, [sp, #0x210]',
    'str xzr, [sp, #0x228]',  # OR-status
    'cmp x25, #0', 'b.eq cc_done',
    'mov x19, xzr',  # index (callee-saved x19)
    'cc_loop:',
    'cmp x19, x26', 'b.hs cc_done',
    'cmp x19, #64', 'b.hs cc_done',
    'ldr x0, [x25, x19, lsl #3]', 'mov x1, xzr', 'mov x2, xzr', 'mov w3, #1',
    'blr x27',
    'ldr x12, [sp, #0x228]', 'orr x12, x12, x0', 'str x12, [sp, #0x228]',
    'add x19, x19, #1', 'b cc_loop', 'cc_done:',
    'ldr x12, [sp, #0x228]', 'str x12, [x21, #0x168]',  # idx45 OR status of per-handle ConnectController
]

# PartitionInfo count after connect -> idx48 status, idx49 count
cb += mi('x12', 0x138) + ['ldr x24, [x23, x12]'] if False else mi('x12', 0x138) + ['ldr x24, [x23, #0x138]']
cb += ['mov w0, #2'] + mi('x12', PGUID_RVA) + [
    'add x1, x20, x12', 'mov x2, xzr', 'add x3, sp, #0x220', 'add x4, sp, #0x228',
    'str xzr, [sp, #0x220]', 'str xzr, [sp, #0x228]', 'blr x24',
    'str x0, [x21, #0x180]', 'ldr x10, [sp, #0x220]', 'str x10, [x21, #0x188]',
]
# Re-read BlockIo handle count -> +0x198 slot51, BlockIo2? store into slot 46? Already pre-CC count at 47 (0x178). Store post-CC BlockIo count into slot 51 (0x198)
cb += ['ldr x24, [x23, #0x138]', 'mov w0, #2'] + mi('x12', 0x191a8) + [
    'add x1, x20, x12', 'mov x2, xzr', 'add x3, sp, #0x230', 'add x4, sp, #0x238',
    'str xzr, [sp, #0x230]', 'str xzr, [sp, #0x238]', 'blr x24',
    'ldr x10, [sp, #0x230]', 'str x10, [x21, #0x198]',
]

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


def patch_pe():
    en = build_blob('v15_entry', ENTRY_ASM)
    cb = build_blob('v15_cb', CB_ASM)
    print('sizes: entry', hex(len(en)), 'cb', hex(len(cb)))
    assert ENTRY_RVA + len(en) <= CB_RVA
    assert CB_RVA + len(cb) <= DIAG_RVA
    check_liveness_and_branches(en, ENTRY_RVA, 'en')
    check_liveness_and_branches(cb, CB_RVA, 'cb')
    print('static liveness & branch checks PASSED')

    orig = open(SRC_EFI, 'rb').read()
    b = bytearray(add_pe_section(orig, '.diag', DIAG_SEC_RVA, DIAG_SEC_SIZE, 0xE0000020))

    # Restore original 0x8f28..0x8f30 bytes (NO W-LUN skip hook) so native 0xD0 flow incl. 0x9e70 runs!
    b[0x8f28:0x8f30] = orig[0x8f28:0x8f30]
    # Keep the 13 non-fatal failure branch NOPs after 0x8e28/0x8e84 so TUR failure doesn't abort 0xD0 init
    nops_at = [0x8f3c, 0x8f48, 0x8f64, 0x8f70, 0x8f7c, 0x8f94, 0x8fa0, 0x8fac, 0x8fc4, 0x8fdc, 0x8fe8, 0x8ff4, 0x9008]
    for o in nops_at:
        b[o:o+4] = struct.pack('<I', 0xd503201f)
    def eb(a, t):
        return struct.pack('<I', 0x14000000 | (((t - a) >> 2) & 0x3ffffff))
    b[0x2cb8:0x2cbc] = eb(0x2cb8, ENTRY_RVA)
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
