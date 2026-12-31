import struct, subprocess, os

W = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work'
d = open(r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1\itn-exp.bin', 'rb').read()
off = 8
rd = None
while off + 24 <= len(d):
    nm = d[off:off + 16].split(b'\0')[0].decode('latin1')
    n = struct.unpack_from('<I', d, off + 16)[0]
    if nm == 'ramdisk':
        rd = d[off + 24:off + 24 + n]
        break
    off += 24 + n + (-n % 16)
open(W + r'\payload_rd.img', 'wb').write(rd)
print('payload ramdisk size', len(rd), 'first 64 hex', rd[:64].hex(), 'at 32', rd[32:36])

WSL_W = '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work'
APFS = f'{WSL_W}/upstream/tools/apfs/apfs.py'
IMG = f'{WSL_W}/payload_rd.img'
for cmd in [['info'], ['ls', IMG]]:
    r = subprocess.run(['wsl', '-d', 'Ubuntu-24.04', '--', 'python3', APFS, cmd[0], IMG] + cmd[1:], capture_output=True, text=True)
    print('===', cmd, '===')
    print((r.stdout or '')[:2000], (r.stderr or '')[:300])
