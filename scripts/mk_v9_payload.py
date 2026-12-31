import os, struct, subprocess

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
W = os.path.join(BASE, 'work')
SRC = os.path.join(BASE, 'baseline', 'ios-on-rmx3366-exp-v1', 'itn-exp.bin')
KERN = os.path.join(W, 'mach-ufs9-diag')
DST = os.path.join(W, 'itn-ufs9-diag.bin')

wsl_src = '/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2/BUILD/obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837'
subprocess.run(['wsl', '-d', 'Ubuntu-24.04', '--', 'cp', wsl_src, '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/mach-ufs9-diag'], check=True)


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
        nb = name.encode('latin1')
        out += nb.ljust(16, b'\0') + struct.pack('<II', len(data), res) + data
        out += b'\0' * (-len(data) % 16)
    struct.pack_into('<I', out, 4, len(out) - 8)
    open(path, 'wb').write(out)
    return len(out)


items = unpack(SRC)
kernel = open(KERN, 'rb').read()
assert b'HKD found_pa' in kernel, 'kernel missing HKD strings'
assert len(kernel) > 10_000_000
items[0][2] = kernel

cmdline = ('debug=0x8 rd=md0 sb_delay=8 bootcpu=4 cpus=8 cs_enforcement_disable=1 board=instantnoodle '
           'board_gpu_zap=0x8e21a000 gpu=1 gl=1 adsp=1 adsp_mem=0x91b00000 sound=4 '
           'buttons_volup_vin=1 buttons_voldown_pullup=1 ufs=2 ufs_write=1 var_store=1 '
           'darwin_lba=25374720 darwin_blocks=5242875')
cb = cmdline.encode('ascii') + b'\0'
for it in items:
    if it[0] == 'cmdline':
        it[2] = cb

sz = pack(items, DST)
back = unpack(DST)
assert back[0][2] == kernel
orig = unpack(SRC)
ramdisk_orig = [it[2] for it in orig if it[0] == 'ramdisk'][0]
ramdisk_new = [it[2] for it in back if it[0] == 'ramdisk'][0]
assert ramdisk_orig == ramdisk_new
cmd_back = [it[2].rstrip(b'\0').decode() for it in back if it[0] == 'cmdline'][0]
assert 'ufs_native' not in cmd_back and 'ufs=2 ufs_write=1 var_store=1' in cmd_back
print('wrote', DST, sz, 'kernel bytes', len(kernel))
print('cmdline:', cmd_back)
