"""Read the kernel's live log incrementally through the loader's iphont mailbox bridge.

Usage: iphont_log.py <cursor_hex|0> <out_file>
Prints the header (start, end, total, lost) and writes the text chunk to out_file.
"""
import os
import struct
import sys

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
sys.path.insert(0, FLDIR)
sys.path.insert(0, FLDIR + r'/site-packages')
os.environ['PYTHONPATH'] = FLDIR + r'\site-packages;' + FLDIR + ';' + os.environ.get('PYTHONPATH', '')

import fb_libusb as F

cursor = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0
out = sys.argv[2] if len(sys.argv) > 2 else BASE + r'/work/iphont_chunk.bin'

fb = F.open_fastboot()
print('device', fb.dev.idProduct and hex(fb.dev.idProduct), flush=True)
r = fb.cmd(f'oem iphont-log {cursor:x}', timeout=20000)
print('reply:', r, flush=True)
if not r.startswith('OKAY'):
    sys.exit(1)
fb.read_stream('upload', out)
raw = open(out, 'rb').read()
if len(raw) < 32:
    print('short', len(raw))
    sys.exit(1)
start, end, total, lost = struct.unpack('<4Q', raw[:32])
print(f'start={start} end={end} total={total} lost={lost} text={end - start}')
txt = raw[32:32 + (end - start)].decode('utf-8', 'replace')
open(out + '.txt', 'w', encoding='utf-8').write(txt)