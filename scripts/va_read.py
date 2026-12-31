import sys, time

sys.path.insert(0, r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work')
from dbg_client import fbmod, clear_eps, stage_and_upload

va_hex = sys.argv[1]
sz_hex = sys.argv[2]
out = sys.argv[3]

cmd = f'oem screenshot {int(va_hex, 16):x} {int(sz_hex, 16):x}'
stage_and_upload(cmd, out)
