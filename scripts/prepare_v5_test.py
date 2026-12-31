import struct
import usb.core, usb.backend.libusb1

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
src = BASE + r'/baseline/ios-on-rmx3366-exp-v1/itn-exp.bin'
d = bytearray(open(src, 'rb').read())

off = 8
cmd_off = None
cmd_n = None
ram_start = None
ram_end = None
while off + 24 <= len(d):
    nm = d[off:off + 16].split(b'\0')[0].decode('latin1')
    n = struct.unpack_from('<I', d, off + 16)[0]
    if nm == 'ramdisk':
        ram_start = off
        ram_end = off + 24 + n + (-n % 16)
    if nm == 'cmdline':
        cmd_off = off
        cmd_n = n
        break
    off += 24 + n + (-n % 16)

assert cmd_off is not None and cmd_n == 586, (cmd_off, cmd_n)
cand = ('debug=0x8 rd=md0 sb_delay=8 bootcpu=4 cpus=8 cs_enforcement_disable=1 board=instantnoodle '
        'board_gpu_zap=0x8e21a000 gpu=1 gl=1 adsp=1 adsp_mem=0x91b00000 sound=4 '
        'buttons_volup_vin=1 buttons_voldown_pullup=1 ufs=2 ufs_write=1 var_store=1 '
        'darwin_lba=25374720 darwin_blocks=5242875')
cb = cand.encode('ascii') + b'\0'
assert len(cb) <= 586, len(cb)
new = d[:cmd_off + 24] + cb + b'\0' * (586 - len(cb)) + d[cmd_off + 24 + cmd_n:]
out = BASE + r'/work/itn-ufs5-varstore.bin'
open(out, 'wb').write(new)

print('file size identical:', len(new) == len(d))
print('kernel bytes identical:', d[:ram_start] == new[:ram_start])
print('ramdisk+header bytes identical:', d[ram_start:cmd_off] == new[ram_start:cmd_off])
print('cmdline len:', len(cand))

b = usb.backend.libusb1.get_backend(find_library=lambda x: BASE + r'/baseline/ios-on-rmx3366-exp-v1/libusb-1.0.dll')
ds = [(hex(x.idVendor), hex(x.idProduct), x.bus, x.address) for x in usb.core.find(find_all=True, backend=b) if x.idVendor in (0x18D1, 0x05C6)]
print('USB devices:', ds)
