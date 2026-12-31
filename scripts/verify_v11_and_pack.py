import struct, lzma, zlib, uuid, subprocess, hashlib, os
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
W = BASE + r'\work'
img = open(W + r'\loader-ufs11.img', 'rb').read()
orig = open(BASE + r'\baseline\ios-on-rmx3366-exp-v1\loader-logfix.img', 'rb').read()
dtb = open(BASE + r'\baseline\loader_dtb.bin', 'rb').read()

ksz = struct.unpack_from('<I', img, 8)[0]
body = img[2048:2048 + ksz]
assert body[-len(dtb):] == dtb
dec = zlib.decompress(body[:-len(dtb)], wbits=31)
oksz = struct.unpack_from('<I', orig, 8)[0]
odec = zlib.decompress(orig[2048:2048 + oksz], wbits=31)
assert dec[:0xb0] == odec[:0xb0] and dec[0x3000b0:] == odec[0x3000b0:]

outer = dec[0xb0:0x3000b0]
hlen = struct.unpack_from('<H', outer, 0x30)[0]
assert sum(struct.unpack_from('<%dH' % (hlen // 2), outer[:hlen])) & 0xffff == 0
p1 = hlen
f1sz = outer[p1 + 20] | outer[p1 + 21] << 8 | outer[p1 + 22] << 16
p2 = (p1 + f1sz + 7) & ~7
secp = p2 + 24
ssz = outer[secp] | outer[secp + 1] << 8 | outer[secp + 2] << 16
st = outer[secp + 24:secp + ssz]
inner = lzma.decompress(st, format=lzma.FORMAT_ALONE)
assert len(inner) == struct.unpack_from('<Q', st, 5)[0]
fv = 8
fvlen = struct.unpack_from('<Q', inner, fv + 32)[0]
nb, bl = struct.unpack_from('<II', inner, fv + 56)
assert nb * bl == fvlen and fv + fvlen == len(inner)
hl2 = struct.unpack_from('<H', inner, fv + 0x30)[0]
assert sum(struct.unpack_from('<%dH' % (hl2 // 2), inner[fv:fv + hl2])) & 0xffff == 0

extoff = struct.unpack_from('<H', inner, fv + 0x34)[0]
extsz = struct.unpack_from('<I', inner, fv + extoff + 16)[0]
p = (fv + extoff + extsz + 7) & ~7
guids = []
pe = None
while p + 24 <= len(inner):
    if inner[p:p + 16] == b'\xff' * 16:
        break
    h = inner[p:p + 24]
    fs = h[20] | h[21] << 8 | h[22] << 16
    assert sum(h[i] for i in range(24) if i not in (17, 23)) & 0xff == 0
    u = uuid.UUID(bytes_le=h[:16])
    guids.append(u)
    q = (p + 24 + 3) & ~3
    end = p + fs
    while q + 4 <= end:
        ss = inner[q] | inner[q + 1] << 8 | inner[q + 2] << 16
        stp = inner[q + 3]
        if ss < 4 or q + ss > end:
            break
        if stp == 0x10 and u == uuid.UUID('0D35CD8E-97EA-4F9A-96AF-0F0D89F76567'):
            pe = inner[q + 4:q + ss]
        q = (q + ss + 3) & ~3
    p = (p + fs + 7) & ~7

assert pe is not None and len(pe) == 0x21000
pe_off = struct.unpack_from('<I', pe, 0x3c)[0]
nsec = struct.unpack_from('<H', pe, pe_off + 6)[0]
assert nsec == 4
assert struct.unpack_from('<I', pe, pe_off + 24 + 56)[0] == 0x21000
assert pe_off + 24 + struct.unpack_from('<H', pe, pe_off + 20)[0] + nsec * 40 <= 0x1000
# check last section header fields
last_sh = pe_off + 24 + struct.unpack_from('<H', pe, pe_off + 20)[0] + 3 * 40
vs, va, rs, rp = struct.unpack_from('<IIII', pe, last_sh + 8)
assert (va, vs, rp, rs) == (0x1d000, 0x4000, 0x1d000, 0x4000), (hex(va), hex(vs), hex(rp), hex(rs))
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
assert list(md.disasm(pe[0x8f28:0x8f2c], 0x8f28))[0].mnemonic == 'b'
assert list(md.disasm(pe[0x2cb8:0x2cbc], 0x2cb8))[0].mnemonic == 'b'
print('v11 loader image & .diag PE section offline checks ALL PASSED')

# ---- Pack kernel payload ----
wsl_src = '/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2/BUILD/obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837'
subprocess.run(['wsl', '-d', 'Ubuntu-24.04', '--', 'cp', wsl_src, '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/mach-ufs11-diag'], check=True)
KERN = W + r'\mach-ufs11-diag'
kernel = open(KERN, 'rb').read()
assert b'HKD found_pa' in kernel

def unpack(path):
    d = open(path, 'rb').read()
    magic, size = struct.unpack_from('<II', d, 0)
    assert magic == 0x50554E58
    off, end = 8, 8 + size
    items = []
    while off + 24 <= end:
        name = d[off:off + 16].split(b'\0')[0].decode('latin1')
        if not name:
            break
        n, res = struct.unpack_from('<II', d, off + 16)
        items.append([name, res, d[off + 24:off + 24 + n]])
        off += 24 + n + (-n % 16)
    return items

def pack(items, path):
    out = bytearray(struct.pack('<II', 0x50554E58, 0))
    for name, res, data in items:
        nb2 = name.encode('latin1')
        out += nb2.ljust(16, b'\0') + struct.pack('<II', len(data), res) + data
        out += b'\0' * (-len(data) % 16)
    struct.pack_into('<I', out, 4, len(out) - 8)
    open(path, 'wb').write(out)
    return len(out)

SRC = BASE + r'\baseline\ios-on-rmx3366-exp-v1\itn-exp.bin'
items = unpack(SRC)
items[0][2] = kernel
cmdline = ('debug=0x8 rd=md0 sb_delay=8 bootcpu=4 cpus=8 cs_enforcement_disable=1 board=instantnoodle '
           'board_gpu_zap=0x8e21a000 gpu=1 gl=1 adsp=1 adsp_mem=0x91b00000 sound=4 '
           'buttons_volup_vin=1 buttons_voldown_pullup=1 ufs=2 ufs_write=1 var_store=1 '
           'darwin_lba=25374720 darwin_blocks=5242875')
for it in items:
    if it[0] == 'cmdline':
        it[2] = cmdline.encode('ascii') + b'\0'
DST = W + r'\itn-ufs11-diag.bin'
pack(items, DST)
back = unpack(DST)
assert back[0][2] == kernel
assert [it[2] for it in back if it[0] == 'ramdisk'][0] == [it[2] for it in unpack(SRC) if it[0] == 'ramdisk'][0]
print('payload itn-ufs11-diag.bin packed OK, kernel md5', hashlib.md5(kernel).hexdigest())
