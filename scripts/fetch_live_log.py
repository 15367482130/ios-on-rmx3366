"""Fetch the live kernel log through the loader's incremental reader (oem iphont-log).

Usage: python work/fetch_live_log.py out.txt [tail_bytes]

The loader answers "oem iphont-log <cursor hex>" with OKAY, then stages a block:
  32-byte header, little endian: start, end, total, lost   (counts are offsets in the whole log)
  then (end - start) characters of the kernel log at those offsets.
Only the newest `tail_bytes` (default 1800000) are fetched, in 64 KiB steps.
"""
import os, struct, subprocess, sys, tempfile, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
PY = sys.executable


def pull(cursor):
    fd, tmp = tempfile.mkstemp(suffix='.bin')
    os.close(fd)
    try:
        # fb_libusb's "oem" op only sends cmd; the staged block must be drained in the same process.
        code = (
            "import sys; sys.path.insert(0, r'__DIR__'); import fb_libusb\n"
            "fb = fb_libusb.open_fastboot(0x4EE0, tries=6, delay=1.0)\n"
            "r = fb.cmd('oem iphont-log __CUR__', timeout=20000)\n"
            "if not r.startswith('OKAY'):\n    print('REPLY', r); raise SystemExit(2)\n"
            "fb.read_stream('upload', r'__TMP__')\n"
        ).replace('__DIR__', FLDIR).replace('__CUR__', '%x' % cursor).replace('__TMP__', tmp)
        r = subprocess.run([PY, '-c', code], capture_output=True, text=True, timeout=120, cwd=FLDIR)
        if r.returncode != 0:
            raise RuntimeError('chunk failed: ' + (r.stdout or '') + (r.stderr or ''))
        d = open(tmp, 'rb').read()
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass
    start, end, total, lost = struct.unpack_from('<QQQQ', d, 0)
    return start, end, total, lost, d[32:]


def main():
    out = sys.argv[1]
    tail = int(sys.argv[2]) if len(sys.argv) > 2 else 1800000
    start, end, total, lost, body = pull(0)
    print('total=%d head_start=%d head_end=%d lost=%d' % (total, start, end, lost), flush=True)
    if total == 0:
        open(out, 'wb').write(body[:end - start])
        return
    cursor = max(start, total - tail)
    # round cursor to where a chunk starts cleanly: just try from cursor
    buf = bytearray()
    last_total = total
    while cursor < last_total:
        start, end, total, lost, body = pull(cursor)
        last_total = total
        if end <= cursor:
            break
        if start > cursor:
            buf += ('\n[... %d characters dropped ...]\n' % (start - cursor)).encode()
        buf += body
        cursor = end
        print('  read to %d / %d (%d lost)' % (end, total, lost), flush=True)
    open(out, 'wb').write(buf)
    print('wrote %s (%d bytes)' % (out, len(buf)))


if __name__ == '__main__':
    main()
