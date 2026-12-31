import os, struct, subprocess, uuid, lzma, zlib
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
W = os.path.join(BASE, 'work')
SRC_EFI = os.path.join(W, 'dl_alioth_QcomPkg_Drivers_UFSDxe_UFSDxe.efi')
PATCH_EFI = os.path.join(W, 'UFSDxe_v9.efi')
OUT_IMG = os.path.join(W, 'loader-ufs9.img')

CAVE1_VA = 0x188c0
CAVE2_VA = 0x18ac0
DIAG_RVA = 0x1ba80
DIAG_MAGIC = 0x484b554653564431  # "HKUFSVD1"
PART_GUID = uuid.UUID('8cf2f62c-bc9b-4821-808d-ec9eC421a1a0'.lower())

# Cave 1: functional W-LUN handling (same as v8) + record first-call return codes into DIAG+0xc0/+0xc8
CAVE1_ASM = f"""
.text
.global _start
.equ DIAG_RVA, {DIAG_RVA}
_start:
    adr x20, _start
    mov x12, #0x{CAVE1_VA:x}
    sub x20, x20, x12              // x20 = ImageBase
    mov x12, #0x{DIAG_RVA:x}
    add x21, x20, x12              // x21 = DIAG runtime address

    tbnz w20_dummy, #0, 1f         // placeholder replaced below? no: don't use w20 (we clobbered x20!)
1:
    b done_placeholder
"""

# Write real assembly carefully without clobbering w20/x19 before use!
CAVE1_ASM = f"""
.text
.global _start
_start:
    tbnz w20, #7, wlun
    b 0x8f30

wlun:
    cmp w20, #0xd0
    b.ne ret_ctx
    mov x0, x19
    bl 0xa928
    uxtw x10, w0
    adr x9, _start
    mov x12, #0x{CAVE1_VA:x}
    sub x9, x9, x12               // ImageBase in x9 (a928/a328 preserve x19,x20; x9 caller-saved, compute AFTER calls)
    mov x12, #0x{DIAG_RVA:x}
    add x9, x9, x12               // x9 = DIAG runtime
    str x10, [x9, #0xc0]          // Cave1 a928 result -> +0xc0

    mov x0, x19
    bl 0xa328
    uxtw x10, w0
    adr x9, _start
    mov x12, #0x{CAVE1_VA:x}
    sub x9, x9, x12
    mov x12, #0x{DIAG_RVA:x}
    add x9, x9, x12
    str x10, [x9, #0xc8]          // Cave1 a328 result -> +0xc8

ret_ctx:
    b 0x8f00
"""

# Cave 2: epilogue diagnostics; entered from 0x2cb8 via b CAVE2_VA, exits via b 0x2cbc with x0=0
# Uses x20 = ImageBase, x21 = DIAG, x22 = scratch ptr, x23..x26 scratch (all restored by UfsMainInit epilogue)
CAVE2_ASM = f"""
.text
.global _start
_start:
    sub sp, sp, #0x200
    adr x20, _start
    mov x12, #0x{CAVE2_VA:x}
    sub x20, x20, x12             // x20 = ImageBase
    mov x12, #0x{DIAG_RVA:x}
    add x21, x20, x12             // x21 = DIAG

    // re-run 0xa928(d0_ctx) and 0xa328(d0_ctx) to get fresh results & return codes
    mov x12, #0x19d30
    add x12, x20, x12
    ldr x22, [x12]                // x22 = d0_ctx
    str x22, [x21, #0x10]

    cbz x22, skip_a_calls
    mov x0, x22
    bl 0xa928
    uxtw x10, w0
    str x10, [x21, #0x20]
    mov x0, x22
    bl 0xa328
    uxtw x10, w0
    str x10, [x21, #0x28]
    b after_a_calls
skip_a_calls:
    str xzr, [x21, #0x20]
    str xzr, [x21, #0x28]
after_a_calls:

    // hc fields: hc RVA = 0x1b0c0
    mov x12, #0x1b0c0
    add x13, x20, x12             // x13 = hc
    ldrb w2, [x13, #0x9a]
    ldrb w3, [x13, #0x89]
    ldrb w4, [x13, #0x88]
    ldrb w5, [x13, #0x94]
    orr x6, x2, x3, lsl #8
    orr x6, x6, x4, lsl #16
    orr x6, x6, x5, lsl #24
    str x6, [x21, #0x30]

    // 8 bLUEnable bytes at hc[0xc8 + i*0x14]
    add x6, x13, #0xc8
    mov x7, xzr
    mov x8, xzr
lu_loop:
    ldrb w9, [x6]
    lsl x9, x9, x8
    orr x7, x7, x9
    add x8, x8, #8
    add x6, x6, #0x14
    cmp x8, #64
    b.ne lu_loop
    str x7, [x21, #0x38]

    // CR table: LUN i ctx at RVA 0x19370 + i*0x110, Handle at 0x19368 + i*0x110
    mov x12, #0x19370
    add x13, x20, x12
    ldr x14, [x13]                // LUN0 ctx
    str x14, [x21, #0x40]
    ldr x14, [x13, #-8]           // LUN0 Handle (0x19368)
    str x14, [x21, #0x48]
    ldr x14, [x13, #0x110]        // LUN1 ctx (0x19370+0x110 = 0x19480)
    str x14, [x21, #0x50]

    // RPMB ctx global at RVA 0x19e40
    mov x12, #0x19e40
    add x12, x20, x12
    ldr x14, [x12]
    str x14, [x21, #0x58]

    // bitmask of non-null ctx for LUN 0..7 -> +0x78
    mov x12, #0x19370
    add x13, x20, x12
    mov x7, xzr
    mov x8, xzr
cr_loop:
    ldr x9, [x13]
    cmp x9, #0
    cset x9, ne
    lsl x9, x9, x8
    orr x7, x7, x9
    add x8, x8, #1
    mov x12, #0x110
    add x13, x13, x12
    cmp x8, #8
    b.ne cr_loop
    str x7, [x21, #0x78]

    // GetCardInfo(0x9058) on d0_ctx into sp+0x20
    cbz x22, skip_9058
    mov x0, x22
    add x1, sp, #0x20
    bl 0x9058
    sxtw x10, w0
    str x10, [x21, #0x60]
    ldrb w2, [sp, #0x22]          // card_info+2 = bNumberLU
    ldr w3, [sp, #0x74]           // card_info+0x54 = LUN bitmask
    ldr w4, [sp, #0x4c]           // card_info+0x2c
    uxtw x3, w3
    uxtw x4, w4
    orr x6, x2, x3, lsl #8
    orr x6, x6, x4, lsl #40
    str x6, [x21, #0x68]
    b after_9058
skip_9058:
    str xzr, [x21, #0x60]
after_9058:

    // gBS LocateHandleBuffer: gBS pointer at RVA 0x1a8e0
    mov x12, #0x1a8e0
    add x12, x20, x12
    ldr x23, [x12]                // x23 = gBS
    ldr x24, [x23, #0x138]        // LocateHandleBuffer ptr

    // 1) BlockIo GUID at RVA 0x191a8
    mov w0, #2
    mov x12, #0x191a8
    add x1, x20, x12
    mov x2, xzr
    add x3, sp, #0xd0             // &count
    add x4, sp, #0xd8             // &handles_buf
    str xzr, [sp, #0xd0]
    str xzr, [sp, #0xd8]
    blr x24
    str x0, [x21, #0x80]
    ldr x10, [sp, #0xd0]
    str x10, [x21, #0x88]

    // Iterate handles via gBS->HandleProtocol (offset 0x98) -> count non-logical & capture first raw Media info
    ldr x25, [sp, #0xd8]          // handles array
    ldr x26, [sp, #0xd0]          // count
    mov x12, #0x98
    add x12, x23, x12
    ldr x22, [x12]                // x22 = HandleProtocol fn ptr (x22 no longer needed for d0_ctx)
    mov x12, #0x191a8
    add x27, x20, x12             // x27 = &BlockIoGuid

    mov x7, xzr                   // non-null bio count
    mov x6, xzr                   // raw non-logical & present count
    mov x28, xzr                  // first raw block_size
    mov x11, xzr                  // first raw last_block (keep in memory instead of x11 since clobbered by blr? x11 caller-saved -> store on stack!)
    str xzr, [sp, #0xf0]          // first raw last_block
    str xzr, [sp, #0xf8]          // first raw packed flags
    str xzr, [sp, #0x100]         // first raw bio ptr

    cmp x25, #0
    b.eq bio_iter_done
    mov x13, xzr                  // index i
bio_iter:
    cmp x13, x26
    b.hs bio_iter_done
    cmp x13, #64
    b.hs bio_iter_done
    ldr x0, [x25, x13, lsl #3]    // handles[i]
    mov x1, x27
    add x2, sp, #0x1d0
    str xzr, [sp, #0x1d0]
    blr x22
    cbnz x0, bio_next
    ldr x14, [sp, #0x1d0]         // bio*
    cbz x14, bio_next
    ldr x15, [x14, #8]            // media*
    cbz x15, bio_next
    add x7, x7, #1
    ldrb w3, [x15, #5]            // present
    ldrb w4, [x15, #6]            // logical
    cbz w3, bio_next
    cbnz w4, bio_next
    add x6, x6, #1
    cmp x6, #1
    b.ne bio_next
    str x14, [sp, #0x100]
    ldr w3, [x15, #0xc]           // block_size
    uxtw x3, w3
    str x3, [sp, #0x108]
    ldr x4, [x15, #0x18]          // last_block
    str x4, [sp, #0xf0]
    ldrb w3, [x15, #4]            // removable
    ldrb w5, [x15, #7]            // read_only
    orr x5, x3, x5, lsl #8
    str x5, [sp, #0xf8]
bio_next:
    add x13, x13, #1
    b bio_iter
bio_iter_done:
    str x7, [x21, #0x90]          // total BlockIo handles with valid bio+media
    str x6, [x21, #0x98]          // raw present non-logical BlockIo count
    ldr x10, [sp, #0x108]
    str x10, [x21, #0xa0]         // first raw block_size
    ldr x10, [sp, #0xf0]
    str x10, [x21, #0xa8]         // first raw last_block
    ldr x10, [sp, #0xf8]
    str x10, [x21, #0xb0]         // first raw (removable | read_only<<8)

    // 2) PartitionInfo GUID at RVA DIAG_RVA + 0x100 (= 0x1bb80)
    mov x12, #0x{DIAG_RVA + 0x100:x}
    add x1, x20, x12
    mov w0, #2
    mov x2, xzr
    add x3, sp, #0x120
    add x4, sp, #0x128
    str xzr, [sp, #0x120]
    str xzr, [sp, #0x128]
    ldr x24, [x23, #0x138]        // reload LocateHandleBuffer
    blr x24
    str x0, [x21, #0xb8]
    ldr x10, [sp, #0x120]
    str x10, [x21, #0xd0]

    // head & tail magic
    movz x12, #0x4431
    movk x12, #0x5653, lsl #16
    movk x12, #0x5546, lsl #32
    movk x12, #0x484b, lsl #48
    str x12, [x21, #0]
    movz x12, #0x454e
    movk x12, #0x444e, lsl #16
    movk x12, #0x4544, lsl #32
    movk x12, #0x4646, lsl #48
    str x12, [x21, #0xf0]

    add sp, sp, #0x200
    mov x0, xzr
    b 0x2cbc
"""


def run_wsl(cmd):
    r = subprocess.run(['wsl', '-d', 'Ubuntu-24.04', '--', 'bash', '-c', cmd], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f'WSL failed:\n{r.stdout}\n{r.stderr}')
    return r.stdout


def expand_mov_imm(asm):
    import re
    out = []
    for ln in asm.splitlines():
        m = re.match(r'^(\s*)mov\s+(x\d+),\s*#(0x[0-9a-fA-F]+|\d+)\s*$', ln)
        if m:
            ind, reg, imm_s = m.groups()
            v = int(imm_s, 0)
            if v > 0xffff:
                parts = []
                for shift in range(0, 64, 16):
                    chunk = (v >> shift) & 0xffff
                    if shift == 0:
                        parts.append(f'{ind}movz {reg}, #{chunk}')
                    elif chunk != 0:
                        parts.append(f'{ind}movk {reg}, #{chunk}, lsl #{shift}')
                out.extend(parts)
                continue
        out.append(ln)
    return '\n'.join(out)


def build_cave(name, asm, va):
    asm = expand_mov_imm(asm)
    sfile = os.path.join(W, name + '.S')
    ofile = os.path.join(W, name + '.o')
    bfile = os.path.join(W, name + '.bin')
    open(sfile, 'w', encoding='utf-8').write(asm)
    wbase = '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work'
    cmd = (f"clang --target=aarch64-none-elf -c {wbase}/{name}.S -o {wbase}/{name}.o && "
           f"ld.lld -m aarch64elf -nostdlib -Ttext=0x{va:x} -e _start --oformat=binary {wbase}/{name}.o -o {wbase}/{name}.bin && "
           f"ls -l {wbase}/{name}.bin")
    out = run_wsl(cmd)
    b = open(bfile, 'rb').read()
    print(name, 'size', len(b), hex(len(b)))
    return b


def patch_pe():
    c1 = build_cave('ufs_cave1', CAVE1_ASM, CAVE1_VA)
    c2 = build_cave('ufs_cave2', CAVE2_ASM, CAVE2_VA)
    assert len(c1) <= CAVE2_VA - CAVE1_VA, f'cave1 too big {len(c1):#x}'
    assert CAVE2_VA + len(c2) < 0x19000, f'cave2 too big {len(c2):#x}'

    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    print('--- Cave1 disasm ---')
    for i in md.disasm(c1, CAVE1_VA):
        print(f'{i.address:06x}: {i.mnemonic:8s} {i.op_str}')
    print('--- Cave2 disasm ---')
    for i in md.disasm(c2, CAVE2_VA):
        print(f'{i.address:06x}: {i.mnemonic:8s} {i.op_str}')

    # verify bl targets in caves point to expected RVAs
    for ins in md.disasm(c1, CAVE1_VA):
        if ins.mnemonic == 'bl':
            t = int(ins.op_str.lstrip('#'), 16)
            assert t in (0xa928, 0xa328), (hex(ins.address), hex(t))
    for ins in md.disasm(c2, CAVE2_VA):
        if ins.mnemonic == 'bl':
            t = int(ins.op_str.lstrip('#'), 16)
            assert t in (0xa928, 0xa328, 0x9058), (hex(ins.address), hex(t))
        if ins.mnemonic in ('b',) and ins.address >= CAVE2_VA:
            t = int(ins.op_str.lstrip('#'), 16)
            # all b targets must be inside cave2 or exit 0x2cbc
            assert (CAVE2_VA <= t < CAVE2_VA + len(c2)) or t == 0x2cbc, (hex(ins.address), hex(t))

    orig = open(SRC_EFI, 'rb').read()
    b = bytearray(orig)
    assert b[CAVE1_VA:0x18b00] == b'\x00' * (0x18b00 - CAVE1_VA)
    assert b[DIAG_RVA:DIAG_RVA + 0x120] == b'\x00' * 0x120

    # hook 0x8f28 -> b CAVE1_VA ; nop
    def enc_b(addr, target):
        d = target - addr
        assert d % 4 == 0 and -(1 << 27) <= d < (1 << 27)
        return struct.pack('<I', 0x14000000 | ((d >> 2) & 0x3ffffff))
    b[0x8f28:0x8f30] = enc_b(0x8f28, CAVE1_VA) + struct.pack('<I', 0xd503201f)

    # hook 0x2cb8 -> b CAVE2_VA (was mov x0, x26; Cave2 sets x0=0 and branches to 0x2cbc)
    b[0x2cb8:0x2cbc] = enc_b(0x2cb8, CAVE2_VA)

    # caves
    b[CAVE1_VA:CAVE1_VA + len(c1)] = c1
    b[CAVE2_VA:CAVE2_VA + len(c2)] = c2

    # PartitionInfo GUID in .data at DIAG_RVA + 0x100
    b[DIAG_RVA + 0x100:DIAG_RVA + 0x110] = PART_GUID.bytes_le

    # verify untouched outside allowed regions
    allowed = [(0x8f28, 0x8f30), (0x2cb8, 0x2cbc), (CAVE1_VA, 0x18b00), (DIAG_RVA, DIAG_RVA + 0x110)]
    for idx in range(len(b)):
        if b[idx] != orig[idx]:
            assert any(a <= idx < z for a, z in allowed), f'unexpected diff at {idx:#x}'

    open(PATCH_EFI, 'wb').write(b)
    print('PE diff verified OK, size', len(b))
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
