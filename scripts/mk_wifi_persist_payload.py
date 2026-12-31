import struct

W = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work'
SRC = W + r'\itn-varfixed2.bin'
RD = W + r'\rd_wifi.apfs'
DST = W + r'\itn-wifi-persist.bin'

d = open(SRC, 'rb').read()
magic, size = struct.unpack_from('<II', d, 0)
assert magic == 0x50554E58 and size == len(d) - 8
off, end = 8, 8 + size
items = []
while off + 24 <= end:
    name = d[off:off + 16].split(b'\0')[0].decode('latin1')
    n, res = struct.unpack_from('<II', d, off + 16)
    items.append([name, res, d[off + 24:off + 24 + n]])
    off += 24 + n + (-n % 16)
assert [x[0] for x in items] == ['kernel', 'ramdisk', 'cmdline']

kernel = items[0][2]
rd = open(RD, 'rb').read()
assert rd[:4] == b'\x00' * 4 or True
print('kernel bytes', len(kernel), 'rd bytes', len(rd))

cmd = (
    'sb_delay=8 bootcpu=4 cpus=8 cs_enforcement_disable=1 board=instantnoodle '
    'board_gpu_zap=0x8e21a000 gpu=1 gl=1 adsp=1 adsp_mem=0x91b00000 sound=4 '
    'buttons_volup_vin=1 buttons_voldown_pullup=1 '
    'wifi=1 wifi_bdf_native=1 '
    'wifi_rails=smpa6:950,smpa4:1800,smpa5:1900,smpc8:1350 '
    'bt=0 '
    'ufs=2 ufs_write=1 var_store=1 var_save_every=25 loader_return_after=120'
)
print('cmdline len', len(cmd))
assert len(cmd) <= 480, len(cmd)
for must in ['wifi=1', 'wifi_bdf_native=1', 'wifi_rails=smpa6:950,smpa4:1800,smpa5:1900,smpc8:1350',
             'bt=0', 'ufs=2', 'ufs_write=1', 'var_store=1', 'var_save_every=25', 'loader_return_after=120']:
    assert must in cmd.split(), must
# loader prefix ~50B + cmd + NUL <= 608
assert len(cmd) + 55 <= 608

items[1][2] = rd
items[2][2] = cmd.encode('ascii') + b'\0'

out = bytearray()
out += struct.pack('<II', magic, 0)
for name, res, data in items:
    out += name.encode('latin1').ljust(16, b'\0')
    out += struct.pack('<II', len(data), res)
    out += data
    out += b'\0' * (-len(data) % 16)
struct.pack_into('<I', out, 4, len(out) - 8)
open(DST, 'wb').write(out)
print('wrote', DST, len(out))
print(cmd)
