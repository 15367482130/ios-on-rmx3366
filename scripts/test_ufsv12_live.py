import os, subprocess, sys, time, re

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
IMG = W + r'/loader-ufs12.img'
PAY = W + r'/itn-ufs12-diag.bin'
FB = r'C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe'
PY = sys.executable


def run(args, timeout=120, cwd=None):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


def pids():
    try:
        import usb.core, usb.backend.libusb1
        b = usb.backend.libusb1.get_backend(find_library=lambda x: FLDIR + r'/libusb-1.0.dll')
        return [hex(x.idProduct).lower() for x in usb.core.find(find_all=True, backend=b) if x.idVendor == 0x18D1]
    except Exception as e:
        return ['err:' + str(e)]


def s64(v):
    return v - (1 << 64) if v & (1 << 63) else v


LABELS = {
    0: 'head_magic', 1: 'ImageBase', 2: 'LUN0_ctx', 3: 'LUN0_Handle', 4: 'LUN0_BlockIo',
    5: 'A_bio_ReadBlocks_status', 6: 'A_buf[0..7]', 7: 'A_buf[8..15]', 8: 'A_hdr_size|crc', 9: 'A_entries_lba',
    10: 'A_hc_flags(st0,44,45,46,48)', 11: 'A_err_total|head', 12: 'A_codes[0,1]', 13: 'A_codes[2,3]', 14: 'A_codes[4,5]', 15: 'A_code[6]',
    16: 'saved_IS|reg38', 17: 'saved_3a4|3a8', 18: 'saved_3ac|3b0', 19: 'saved_3b4(40cc)',
    20: 'B_raw_0x91b8_ret', 21: 'B_buf[0..7]', 22: 'B_buf[8..15]', 23: 'B_hc_flags', 24: 'B_err_total|head',
    25: 'B_codes[0,1]', 26: 'B_codes[2,3]', 27: 'B_codes[4,5]', 28: 'B_code[6]',
    29: 'B_sense[0..7]', 30: 'B_sense[8..15]',
    31: 'C_TUR_ret', 32: 'C_TUR_sense[0..7]', 33: 'C_TUR_sense[8..15]',
    34: 'mmio_base', 35: 'IS|IE', 36: 'HCS|UTRLRSR', 37: 'UTRLBA|U', 38: 'UTRLDBR|CLR',
    39: 'UTRD0_q0', 40: 'UTRD0_q1', 41: 'UTRD0_q2', 42: 'UTRD1_q0',
    43: 'media_q0', 44: 'media_q1', 45: 'CC_LUN0_status',
    46: 'post_LocateBlockIo_status', 47: 'post_BlockIo_cnt', 48: 'LocatePartInfo_status', 49: 'PartInfo_cnt',
    50: 'Cave1_a328_first', 51: 'Cave1_a928_first',
    52: 'callback_ran_marker', 53: 'CreateEventEx_RTB_status', 54: 'CreateEvent_timer_status', 55: 'SetTimer_status',
    63: 'tail_magic',
}


def sense_bytes(lo, hi):
    return [((lo if i < 8 else hi) >> (8 * (i if i < 8 else i - 8))) & 0xff for i in range(16)]


def decode_hkd(txt):
    m = re.search(r'HKD found_pa\s+([0-9a-fA-F]+)', txt)
    if not m:
        print('HKD mailbox NOT found in kernel log', flush=True)
        return False
    print('HKD mailbox found at PA =', m.group(1), flush=True)
    slots = {}
    for ln in txt.splitlines():
        mm = re.search(r'HKD (\d\d)\s+([0-9a-fA-F]{16})', ln)
        if mm:
            slots[int(mm.group(1))] = int(mm.group(2), 16)
    for idx in sorted(slots):
        lbl = LABELS.get(idx, '')
        if lbl or slots[idx] != 0:
            extra = f' signed={s64(slots[idx])}' if idx in (5, 20, 31) else ''
            print(f'  [{idx:02d}] {lbl}: {slots[idx]:#018x}{extra}', flush=True)
    if slots.get(52) == 0:
        print('  !! CALLBACK NEVER RAN (check event registration statuses 53-55)', flush=True)
    cs = []
    for s in (12, 13, 14):
        cs += [slots.get(s, 0) & 0xffffffff, (slots.get(s, 0) >> 32) & 0xffffffff]
    cs.append(slots.get(15, 0) & 0xffffffff)
    print('  -> A ring codes after Test A:', [hex(c) for c in cs], flush=True)
    for tag, a, b in [('TestB sense', 29, 30), ('TUR sense', 32, 33)]:
        sb = sense_bytes(slots.get(a, 0), slots.get(b, 0))
        print(f'  -> {tag}: {sb} (resp={sb[0]:#x}, SK={sb[2]&0xf}, ASC={sb[12]:#x}, ASCQ={sb[13]:#x})', flush=True)
    return True


print('initial USB PIDs:', pids(), flush=True)
rc_d, out_d = run([FB, 'getvar', 'product'], timeout=15)
print('initial fastboot product:', rc_d, out_d.strip()[-80:], flush=True)
if 'kona' not in out_d:
    sys.exit('phone is not in ABL D00D fastboot (expected product: kona)')

rc, out = run([FB, 'flash', 'recovery', IMG], timeout=90)
print('flash recovery loader-ufs12.img rc=', rc, out[-160:], flush=True)
if rc != 0:
    sys.exit(3)
run([FB, 'reboot', 'recovery'], timeout=30)

t0 = time.time()
up = False
while time.time() - t0 < 120:
    if '0x4ee0' in pids():
        rc, out = run([PY, FL, 'getvar', 'product'], timeout=25, cwd=FLDIR)
        if rc == 0 and 'xnuloader' in out:
            up = True
            print(f'v12 xnuloader up in {time.time()-t0:.1f}s: {out[-80:]}', flush=True)
            break
    time.sleep(3)

if not up:
    print('v12 xnuloader did NOT come up in 120s; final USB PIDs=', pids(), flush=True)
    sys.exit(2)

rc, out = run([PY, FL, 'flash', IMG, '../system.apfs', PAY], timeout=700, cwd=FLDIR)
with open(W + '/v12_flash_out.txt', 'w') as f:
    f.write(out)
print(f'v12 flash rc={rc} tail={out[-200:]!r}', flush=True)
if rc != 0:
    print('USB PIDs after failed flash:', pids(), flush=True)
    sys.exit(5)

for idx, wait_s in enumerate((12, 20, 25), 1):
    time.sleep(wait_s)
    lp = W + f'/v12_live{idx}.txt'
    rc, out = run([PY, FL, 'log', lp], timeout=180, cwd=FLDIR)
    print(f'v12 live log {idx} rc={rc} {out[-120:]!r}', flush=True)
    if os.path.exists(lp):
        txt = open(lp, 'rb').read().decode('utf-8', 'replace')
        print(f'  [sample {idx}] chars={len(txt)}', flush=True)
        if decode_hkd(txt):
            for ln in txt.splitlines():
                lo = ln.lower()
                if ('ufs:' in lo or 'var_store' in lo or 'rufs' in lo or 'takes writes' in lo
                        or 'touch' in lo or 'digitizer' in lo) and 'HKD' not in ln and 'firmware table' not in lo:
                    if 'touch:' in lo or 'digitizer' in lo or 'ufs' in lo or 'var_store' in lo or 'rufs' in lo or 'takes writes' in lo:
                        print('  K:', ln[:220], flush=True)
            break
