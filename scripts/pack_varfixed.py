import struct, subprocess, hashlib, os

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
W = BASE + r'\work'
SRC = BASE + r'\baseline\ios-on-rmx3366-exp-v1\itn-exp.bin'
DST = W + r'\itn-varfixed.bin'

# Verify rd_fixed.apfs via apfs.py in WSL and confirm /bin/var_store content
r = subprocess.run(['wsl', '-d', 'Ubuntu-24.04', '--', 'python3',
                    '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs/apfs.py',
                    'cat', '/root/work/rd_fixed.apfs', 'bin/var_store'],
                   capture_output=True)
assert r.returncode == 0 and len(r.stdout) > 50000, r.stderr.decode()
assert b'kern.hackios.var_save' in r.stdout and b'kern.hakios.' not in r.stdout
print('rd_fixed.apfs /bin/var_store verified via apfs.py, size', len(r.stdout))

# copy rd_fixed.apfs to Windows work dir
subprocess.run(['wsl', '-d', 'Ubuntu-24.04', '--', 'cp', '/root/work/rd_fixed.apfs', '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/rd_fixed.apfs'], check=True)
rd_bytes = open(W + r'\rd_fixed.apfs', 'rb').read()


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
orig_k = [it[2] for it in items if it[0] == 'kernel'][0]
for it in items:
    if it[0] == 'ramdisk':
        it[2] = rd_bytes
    elif it[0] == 'cmdline':
        it[2] = b''  # remove placeholder, re-append below cleanly
items = [it for it in items if not (it[0] == 'cmdline' and it[2] == b'')]
cmdline = ('sb_delay=8 bootcpu=4 cpus=8 cpufreq=1 cs_enforcement_disable=1 board=instantnoodle '
           'board_gpu_zap=0x8e21a000 gpu=1 gl=1 adsp=1 adsp_mem=0x91b00000 sound=4 '
           'buttons_volup_vin=1 buttons_voldown_pullup=1 ufs=2 ufs_write=1 var_store=1 loader_return_after=120')
items.append(['cmdline', 0, cmdline.encode('ascii') + b'\0'])
pack(items, DST)
back = unpack(DST)
assert [it[2] for it in back if it[0] == 'kernel'][0] == orig_k
assert [it[2] for it in back if it[0] == 'ramdisk'][0] == rd_bytes
print('wrote', DST, 'payload bytes', os.path.getsize(DST), 'cmdline len', len(cmdline))

import usb.core, usb.backend.libusb1
b = usb.backend.libusb1.get_backend(find_library=lambda x: BASE + r'\baseline\ios-on-rmx3366-exp-v1\libusb-1.0.dll')
print('current USB PIDs:', [hex(x.idProduct) for x in usb.core.find(find_all=True, backend=b) if x.idVendor in (0x18D1, 0x05C6)])
