import struct, sys
sys.path.insert(0, r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work')
from dbg_client import stage_and_upload
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

W = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work'

# 1) send a known distinct command first, then read reply buffer at 0x98b92000 via hook
import importlib.util
FL = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/baseline/ios-on-rmx3366-exp-v1/fb_libusb.py'
spec = importlib.util.spec_from_file_location('fbmod', FL)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
fb = m.open_fastboot(0x4EE0, tries=3, delay=1)
print('send foobar_test ->', repr(fb.cmd('foobar_test', timeout=8000)))
m.usb.util.dispose_resources(fb.dev)

p1 = W + '/read_replybuf.bin'
stage_and_upload(f'oem screenshot 98b92000 100', p1)
b1 = open(p1, 'rb').read()
print('reply buffer [0x98b92000] first 64 bytes:', b1[:64], b1[:64].hex())

# 2) read USB protocol object at 0x9a0410c8
p2 = W + '/read_usbobj.bin'
stage_and_upload(f'oem screenshot 9a0410c8 100', p2)
b2 = open(p2, 'rb').read()
q = struct.unpack('<32Q', b2[:256])
print('usb obj first qwords:', [hex(x) for x in q[:16]])

# method at +0x10:
fnptr = q[2]
print('method +0x10 pointer:', hex(fnptr))
# read code at fnptr (try reading as VA directly, and also fnptr - slide? first try direct VA)
slide = 0xfffffffff7c92000  # from previous run; recompute dynamically below from live data if needed
p3 = W + '/read_usb_send.bin'
stage_and_upload(f'oem screenshot {fnptr:x} 200', p3)
b3 = open(p3, 'rb').read()
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
print(f'disasm at {fnptr:#x}:')
nz = sum(1 for x in b3[:0x80] if x)
print('nonzero bytes in first 128B:', nz)
for i in md.disasm(b3[:0x100], fnptr):
    print(f'  {i.address:#x}: {i.mnemonic} {i.op_str}')
