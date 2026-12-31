import os, re, struct, subprocess, sys, zlib
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

W = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work'
BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
ZIG = os.path.join(W, 'zigtool', 'zig-windows-x86_64-0.13.0', 'zig.exe')
CSRC = os.path.join(W, 'peek_hook_v2.c')
OBJ = os.path.join(W, 'peek_hook.obj')
HEFI = os.path.join(W, 'peek_hook.efi')
ORIG_EFI = os.path.join(BASE, 'loader_logfix.efi')
OUT_EFI = os.path.join(W, 'loader-peek.efi')
OUT_IMG = os.path.join(W, 'loader-peek.img')

ORIG_BL_SITE = 0xa1006f38
ORIG_TARGET = 0xa1007824
HOOK_TEXT_LINK_VA = 0xa1770000
SEC_RVA = 0x770000

env = dict(os.environ, MSYS_NO_PATHCONV='1')


def pe_hdr(b):
    e = struct.unpack_from('<I', b, 0x3c)[0]
    co = e + 4
    n = struct.unpack_from('<H', b, co + 2)[0]
    osz = struct.unpack_from('<H', b, co + 16)[0]
    opt = co + 20
    return e, co, n, osz, opt


def align_up(x, a):
    return (x + a - 1) & ~(a - 1)


def build_hook():
    r = subprocess.run([ZIG, 'cc', '--target=aarch64-windows-gnu',
        '-Xclang', '-target-feature', '-Xclang', '+el3',
        '-ffreestanding', '-fno-builtin', '-fno-stack-protector', '-fshort-wchar',
        '-mgeneral-regs-only', '-fno-vectorize', '-fno-slp-vectorize', '-Os',
        '-fno-asynchronous-unwind-tables', '-fno-unwind-tables',
        '-c', CSRC, '-o', OBJ], cwd=W, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr)
        sys.exit(1)
    # NO section merging -> keep .text, .rdata, .data, .bss separate so .bss stays SizeOfRawSize=0
    r = subprocess.run([ZIG, 'lld-link', '/subsystem:efi_application', '/entry:hkos_peek_entry',
        '/nodefaultlib', '/base:0xA176F000', '/out:' + HEFI, OBJ],
        cwd=W, env=env, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr)
        sys.exit(1)
    b = open(HEFI, 'rb').read()
    e, co, n, osz, opt = pe_hdr(b)
    sec_align = struct.unpack_from('<I', b, opt + 32)[0]
    secs = []
    for i in range(n):
        o = opt + osz + i * 40
        nm = b[o:o + 8].rstrip(b'\0').decode()
        s_vs, s_va, s_rs, s_rp = struct.unpack_from('<IIII', b, o + 8)
        chars = struct.unpack_from('<I', b, o + 36)[0]
        secs.append((nm, s_vs, s_va, s_rs, s_rp, chars))
    tsec = [s for s in secs if s[0] == '.text'][0]
    code = b[tsec[4]:tsec[4] + tsec[3]]
    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    ins = list(md.disasm(code, HOOK_TEXT_LINK_VA))
    adrs = [i.address for i in ins if i.mnemonic == 'adr']
    assert adrs, 'no adr anchor found'
    for i in ins:
        for tok in re.findall(r'\b(?:v\d+\w*|q\d+|d\d+|s\d+|h\d+)\b', i.op_str):
            raise RuntimeError(f'SIMD/FP register used: {i.mnemonic} {i.op_str}')
    return adrs[0], tsec, secs, code, ins, sec_align, b


for it in range(8):
    va, tsec, secs, code, ins, sec_align, hb = build_hook()
    src = open(CSRC, encoding='utf-8').read()
    m = re.search(r'#define HKOS_ENTRY_VA\s+(0x[0-9a-fA-F]+)ULL', src)
    cur = int(m.group(1), 16)
    print(f'iter {it}: anchor adr VA={va:#x} macro={cur:#x} secs={[(s[0], hex(s[1]), hex(s[2]), hex(s[3])) for s in secs]} sec_align={sec_align:#x}')
    if va == cur:
        break
    src = src[:m.start(1)] + hex(va) + src[m.end(1):]
    open(CSRC, 'w', encoding='utf-8').write(src)
else:
    raise SystemExit('anchor convergence failed')

assert tsec[2] % sec_align == 0
for s in secs:
    assert s[2] % sec_align == 0

orig = open(ORIG_EFI, 'rb').read()
assert len(orig) == 0x13800
orig_word = struct.unpack_from('<I', orig, 0x400 + (ORIG_BL_SITE - 0xa1001000))[0]
expected_orig = 0x54000000 | (((ORIG_TARGET - ORIG_BL_SITE) // 4) << 5)
assert orig_word == expected_orig, hex(orig_word)

new_delta = (HOOK_TEXT_LINK_VA - ORIG_BL_SITE) >> 2
assert abs(new_delta) < (1 << 25)
new_b = 0x14000000 | (new_delta & 0x3ffffff)

out = bytearray(orig)
struct.pack_into('<I', out, 0x400 + (ORIG_BL_SITE - 0xa1001000), new_b)

e, co, n, osz, opt = pe_hdr(orig)
assert n == 4
loader_sec_align = struct.unpack_from('<I', orig, opt + 32)[0]
assert loader_sec_align <= 0x1000
sh_off = opt + osz + n * 40
assert sh_off + 40 <= struct.unpack_from('<I', orig, opt + 60)[0]

# Append all sections from hook.efi preserving relative RVA offsets to .text
appended = []  # list of (name, vs, dst_rva, raw_size_in_pe, raw_bytes, characteristics)
for s in secs:
    nm, s_vs, s_va, s_rs, s_rp, chars = s
    dst_rva = SEC_RVA + (s_va - tsec[2])
    is_bss = (nm == '.bss') or ((chars & 0x80) != 0 and s_rs == 0) or (s_rs == 0)
    raw_bytes = b'' if is_bss else hb[s_rp:s_rp + s_rs]
    raw_sz = 0 if is_bss else len(raw_bytes)
    appended.append((nm, s_vs, dst_rva, raw_sz, raw_bytes, chars, is_bss))
    print(f'map {nm}: dst_rva={dst_rva:#x} vs={s_vs:#x} raw_sz={raw_sz:#x}')

# write section table headers and raw data in sequence
cur_end_rva = SEC_RVA
for idx, (nm, s_vs, dst_rva, raw_sz, raw_bytes, chars, is_bss) in enumerate(appended):
    o_sec = sh_off + 40 * idx
    if is_bss:
        ptr_raw = 0
        new_chars = 0xC0000040  # RW uninitialized data
    else:
        while len(out) % 0x200:
            out.append(0)
        ptr_raw = len(out)
        padded = bytearray(raw_bytes)
        while len(padded) % 0x200:
            padded.append(0)
        out.extend(padded)
        if (chars & 0x20000000) != 0:  # EXECUTE
            new_chars = 0xE0000020  # CODE | EXEC | READ | WRITE
        else:
            new_chars = 0xC0000040  # RW data
    sb = bytearray(40)
    sb[0:8] = (b'.hk' + bytes([ord('a') + idx, 0, 0, 0, 0]))[:8]
    struct.pack_into('<IIII', sb, 8, s_vs, dst_rva, raw_sz, ptr_raw)
    struct.pack_into('<I', sb, 36, new_chars)
    out[o_sec:o_sec + 40] = sb
    cur_end_rva = max(cur_end_rva, dst_rva + align_up(s_vs, 0x1000))

struct.pack_into('<H', out, co + 2, n + len(appended))
size_of_image = align_up(cur_end_rva, 0x1000)
struct.pack_into('<I', out, opt + 56, size_of_image)
struct.pack_into('<I', out, opt + 64, 0)
open(OUT_EFI, 'wb').write(out)
print(f'wrote {OUT_EFI} ({len(out)}B), SizeOfImage={size_of_image:#x}')

# Verify PE structure roundtrip and code byte equality
chk = open(OUT_EFI, 'rb').read()
_, _, nn, _, oopt = pe_hdr(chk)
assert nn == n + len(appended)
for idx, (nm, s_vs, dst_rva, raw_sz, raw_bytes, chars, is_bss) in enumerate(appended):
    a_vs, a_va, a_rs, a_rp = struct.unpack_from('<IIII', chk, oopt + osz + (n + idx) * 40 + 8)
    assert (a_vs, a_va, a_rs) == (s_vs, dst_rva, raw_sz)
    if not is_bss:
        assert chk[a_rp:a_rp + a_rs] == raw_bytes

md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
b_site_off = 0x400 + (ORIG_BL_SITE - 0xa1001000)
patched_ins = list(md.disasm(chk[b_site_off:b_site_off + 4], ORIG_BL_SITE))[0]
print('patched instruction:', patched_ins.mnemonic, patched_ins.op_str)
assert patched_ins.mnemonic == 'b' and int(patched_ins.op_str.lstrip('#'), 16) == HOOK_TEXT_LINK_VA

# Verify all ADRP/ADD targets in hook .text land inside one of our appended sections
ins_full = list(md.disasm(code[:tsec[1]], HOOK_TEXT_LINK_VA))
sec_ranges = [(0xa1000000 + a[2], 0xa1000000 + a[2] + align_up(a[1], 0x1000)) for a in appended]
for i in ins_full:
    if i.mnemonic == 'adrp':
        page = int(i.op_str.split(',')[1].strip().lstrip('#'), 16)
        ok = any(lo <= page < hi for lo, hi in sec_ranges)
        assert ok, f'adrp out of range: {i.address:#x} -> {page:#x}'
print('all adrp pages land inside appended sections OK')

# Pack via proven mk_hdrsize_pack.py and verify roundtrip
r = subprocess.run([sys.executable, os.path.join(W, 'mk_hdrsize_pack.py'), OUT_EFI, OUT_IMG], capture_output=True, text=True)
print(r.stdout.strip())
if r.returncode:
    print(r.stderr)
    sys.exit(1)

src_img = open(os.path.join(BASE, 'baseline/ios-on-rmx3366-exp-v1/loader-logfix.img'), 'rb').read()
new_img = open(OUT_IMG, 'rb').read()


def unpack_boot(d):
    gz = d.find(b'\x1f\x8b\x08', 0x800)
    dec = zlib.decompressobj(16 + zlib.MAX_WBITS)
    blob = dec.decompress(d[gz:])
    assert dec.eof
    return blob, dec.unused_data


b0, dtb0 = unpack_boot(src_img)
b1, dtb1 = unpack_boot(new_img)
fdt_sz = struct.unpack_from('>I', dtb0, 4)[0]
assert dtb0[:fdt_sz] == dtb1[:fdt_sz], 'DTB changed!'
assert b1[:b1.find(b'XNUP', 0x300000 - 0x100)] == b0[:b0.find(b'XNUP', 0x300000 - 0x100)], 'stub before XNUP changed!'


def parse_xnup(blob):
    i = blob.find(b'XNUP', 0x300000 - 0x100)
    sz = struct.unpack_from('<I', blob, i + 4)[0]
    off, end = i + 8, i + 8 + sz
    items = {}
    while off + 24 <= end:
        nm = blob[off:off + 16].split(b'\0')[0].decode('latin1')
        if not nm:
            break
        n2, res = struct.unpack_from('<II', blob, off + 16)
        items[nm] = blob[off + 24:off + 24 + n2]
        off += 24 + n2 + (-n2 % 16)
    return items


x0, x1 = parse_xnup(b0), parse_xnup(b1)
assert set(x0.keys()) == set(x1.keys()), 'XNUP keys changed'
for k in x0:
    if k != 'loader.efi':
        assert x0[k] == x1[k], f'XNUP entry {k} changed'
assert x1['loader.efi'] == bytes(out), 'loader.efi in packed image != patched EFI'
print('ALL PACK ROUNDTRIP CHECKS PASSED. Packed image size:', len(new_img))
