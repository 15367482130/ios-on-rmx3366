import struct, os

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
ORIG = os.path.join(BASE, 'loader_logfix.efi')
HOOK = os.path.join(BASE, 'work', 'hook.efi')
OUT = os.path.join(BASE, 'work', 'loader-gpt-hook.efi')

def pe(b):
    e = struct.unpack_from('<I', b, 0x3c)[0]
    co = e + 4
    n = struct.unpack_from('<H', b, co + 2)[0]
    osz = struct.unpack_from('<H', b, co + 16)[0]
    opt = co + 20
    return e, co, n, osz, opt

orig = open(ORIG, 'rb').read()
hook = open(HOOK, 'rb').read()
e, co, n, osz, opt = pe(orig)
assert n == 4 and struct.unpack_from('<I', orig, opt + 56)[0] == 0x76c000
assert len(orig) == 0x13800

# 1) patch the single BL in block_start()'s failure branch
BL_VA = 0xa100a0c4
bl_off = 0x400 + (BL_VA - 0xa1001000)
assert orig[bl_off:bl_off + 4] == bytes.fromhex('d1e3ff97'), orig[bl_off:bl_off + 4].hex()
HOOK_ENTRY_VA = 0xa1770000
delta = (HOOK_ENTRY_VA - BL_VA) >> 2
assert 0 <= delta < 0x04000000
new_bl = 0x94000000 | delta
out = bytearray(orig)
struct.pack_into('<I', out, bl_off, new_bl)
print(f'patched BL at {BL_VA:#x}: {new_bl:#010x} -> {HOOK_ENTRY_VA:#x}')

# 2) append hook .text as a 5th PE section .hkosc at VA 0x770000
he, hco, hn, hosz, hopt = pe(hook)
assert hn == 1
hvs, hva, hrs, hrp = struct.unpack_from('<IIII', hook, hopt + hosz + 8)
assert hva == 0x1000 and struct.unpack_from('<I', hook, hopt + 16)[0] == 0x1000
hook_text = hook[hrp:hrp + hrs]
hook_vsize = hvs
new_raw_ptr = len(out)
assert new_raw_ptr % 0x200 == 0

sh_off = opt + osz + n * 40
assert sh_off + 40 <= struct.unpack_from('<I', orig, opt + 60)[0]
sec = bytearray(40)
sec[0:8] = b'.hkosc\0\0'
struct.pack_into('<IIII', sec, 8, hook_vsize, 0x770000, hrs, new_raw_ptr)
struct.pack_into('<I', sec, 36, 0x60000020)
out[sh_off:sh_off + 40] = sec
struct.pack_into('<H', out, co + 2, n + 1)
struct.pack_into('<I', out, opt + 56, 0x772000)  # SizeOfImage
out += hook_text
assert len(out) == new_raw_ptr + hrs
open(OUT, 'wb').write(out)
print(f'wrote {OUT}: {len(out)} bytes (orig {len(orig)}), hook .text {hrs:#x} at raw {new_raw_ptr:#x} VA {0xa1770000:#x}')

# verify PE roundtrip
chk = open(OUT, 'rb').read()
_, _, nn, _, oopt = pe(chk)
assert nn == 5
vs, va, rs, rp = struct.unpack_from('<IIII', chk, oopt + osz + 4 * 40 + 8)
assert (vs, va, rs, rp) == (hook_vsize, 0x770000, hrs, new_raw_ptr)
assert chk[rp:rp + hrs] == hook_text
assert chk[bl_off:bl_off + 4] == struct.pack('<I', new_bl)
print('verified')
