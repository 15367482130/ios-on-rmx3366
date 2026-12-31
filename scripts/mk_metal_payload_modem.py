"""Build the Metal test payload from itn-final-persist-modem.bin.

Usage:
  python work/mk_metal_payload.py [--ramdisk PATH] [--extra "metal=2 metal_profile=1 siri_orb=0"] [--out PATH]

- kernel: copied verbatim from itn-final-persist-modem.bin (official itn-exp.bin kernel)
- ramdisk: default work/rd_metal.apfs (rd_wifi.apfs + HKMetal.bundle + libhackiosair.dylib)
- cmdline: fresh epoch=<now> at the head (the loader needs it: no RTC), then the same
  tokens as itn-final-persist-modem.bin, then the extra tokens at the end.
"""
import argparse
import struct
import time

W = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work'
SRC = W + r'\itn-final-persist-modem.bin'
PAYLOAD_LIMIT = 0x04000000 - 0x100000   # loader: PAYLOAD_MAX_SIZE - 1 MB panic log


def parse(p):
    d = open(p, 'rb').read()
    magic, size = struct.unpack_from('<II', d, 0)
    assert magic == 0x50554E58 and size == len(d) - 8, (hex(magic), size, len(d))
    off, end = 8, 8 + size
    it = []
    while off + 24 <= end:
        nm = d[off:off + 16].split(b'\0')[0].decode('latin1')
        n, res = struct.unpack_from('<II', d, off + 16)
        it.append([nm, res, d[off + 24:off + 24 + n]])
        off += 24 + n + (-n % 16)
    return it


def build(items, out_path):
    out = bytearray()
    out += struct.pack('<II', 0x50554E58, 0)
    for name, res, data in items:
        out += name.encode('latin1').ljust(16, b'\0')
        out += struct.pack('<II', len(data), res)
        out += data
        out += b'\0' * (-len(data) % 16)
    struct.pack_into('<I', out, 4, len(out) - 8)
    open(out_path, 'wb').write(out)
    return len(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ramdisk', default=W + r'\rd_metal.apfs')
    ap.add_argument('--extra', default='metal=2 metal_profile=1 siri_orb=0')
    ap.add_argument('--kernel', default=None)
    ap.add_argument('--out', default=None)
    a = ap.parse_args()

    items = parse(SRC)
    assert [x[0] for x in items] == ['kernel', 'ramdisk', 'cmdline']
    if a.kernel:
        items[0][2] = open(a.kernel, 'rb').read()
    rd = open(a.ramdisk, 'rb').read()
    items[1][2] = rd

    old = items[2][2].rstrip(b'\0').decode('ascii')
    toks = [t for t in old.split(' ') if t and not t.startswith('epoch=')]
    # idempotent: drop any metal/camtl/siri_orb tokens that may already be in the base
    drop_pref = ('metal=', 'metal_profile=', 'metal_sync=', 'metal_backend=', 'camtl=', 'siri_orb=', 'mediamtl=', 'log_launchd=', 'touch_lat=', 'applog=', 'applog_name=', 'exctrace=')
    toks = [t for t in toks if not t.startswith(drop_pref)]
    now = int(time.time())
    extra = [t for t in a.extra.split(' ') if t]
    # '!key' drops that key from the base cmdline (not added itself)
    drop_keys = set(t[1:].split('=')[0] for t in extra if t.startswith('!'))
    toks = [t for t in toks if '=' not in t or t.split('=')[0] not in drop_keys]
    extra = [t for t in extra if not t.startswith('!')]
    # an extra token whose key is already in the base cmdline replaces it (e.g. bt=0 for bt=1)
    extra_keys = set(t.split('=')[0] for t in extra if '=' in t)
    toks = [t for t in toks if '=' not in t or t.split('=')[0] not in extra_keys or '-' in t.split('=')[0]]
    cmd = 'epoch=%d %s %s' % (now, ' '.join(toks), ' '.join(extra))
    cmd = cmd.strip()
    print('cmdline len', len(cmd), '(limit 608-55=553)')
    assert len(cmd) + 55 <= 608
    items[2][2] = cmd.encode('ascii') + b'\0'

    out = a.out or (W + r'\itn-metal-epoch.bin')
    n = build(items, out)
    print('wrote', out, n, 'bytes; headroom', PAYLOAD_LIMIT - n)
    assert n <= PAYLOAD_LIMIT, 'payload too big for the loader window'
    chk = parse(out)
    assert chk[0][2] == items[0][2] and chk[1][2] == rd
    print(chk[2][2].rstrip(b'\0').decode('ascii'))


if __name__ == '__main__':
    main()