import os, subprocess, sys, time, re

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
IMG = W + r'/loader-ufs9.img'
PAY = W + r'/itn-ufs9-diag.bin'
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


LABELS = {
    0: 'head_magic',
    1: 'ImageBase',
    2: 'd0_ctx_ptr',
    4: 'epilogue_0xa928_ret',
    5: 'epilogue_0xa328_ret',
    6: 'hc_bNumberLU(lo8)|hc[0x89]|hc[0x88]|hc[0x94]',
    7: 'LU0..7_bLUEnable_bytes',
    8: 'LUN0_ctx_ptr',
    9: 'LUN0_UEFI_Handle',
    10: 'LUN1_ctx_ptr',
    11: 'RPMB_ctx_ptr',
    12: 'GetCardInfo_0x9058_ret',
    13: 'cardInfo_bNumberLU|LUmask|field2c',
    15: 'LUN0..7_has_ctx_bitmask',
    16: 'LocateHandleBuffer(BlockIo)_status',
    17: 'BlockIo_NoHandles_count',
    18: 'BlockIo_handles_valid_bio_media_cnt',
    19: 'raw_present_nonlogical_BlockIo_cnt',
    20: 'first_raw_block_size',
    21: 'first_raw_last_block',
    22: 'first_raw_removable|read_only<<8',
    23: 'LocateHandleBuffer(PartitionInfo)_status',
    24: 'Cave1_first_0xa928_ret',
    25: 'Cave1_first_0xa328_ret',
    26: 'PartitionInfo_NoHandles_count',
    30: 'tail_magic',
}


def decode_hkd(txt):
    m = re.search(r'HKD found_pa\s+([0-9a-fA-F]+)', txt)
    if not m:
        print('HKD mailbox NOT found in kernel log', flush=True)
        return False
    print('HKD mailbox found at physical PA =', m.group(1), flush=True)
    slots = {}
    for ln in txt.splitlines():
        mm = re.search(r'HKD (\d\d)\s+([0-9a-fA-F]{16})', ln)
        if mm:
            slots[int(mm.group(1))] = int(mm.group(2), 16)
    for idx in sorted(slots):
        lbl = LABELS.get(idx, '')
        if lbl or slots[idx] != 0:
            print(f'  [{idx:02d}] {lbl}: {slots[idx]:#x} ({slots[idx]})', flush=True)
    if 6 in slots:
        v = slots[6]
        print(f'  -> hc bNumberLU={v & 0xff}, unit_desc_flag={(v >> 8) & 0xff}, hc88={(v >> 16) & 0xff}, hc94={(v >> 24) & 0xff}', flush=True)
    if 7 in slots:
        print('  -> LU0..7 bLUEnable bytes =', [(slots[7] >> (8 * i)) & 0xff for i in range(8)], flush=True)
    if 13 in slots:
        v = slots[13]
        print(f'  -> cardInfo bNumberLU={v & 0xff}, LUmask={(v >> 8) & 0xffffffff:#x}, field2c={(v >> 40) & 0xffffffff:#x}', flush=True)
    return True


print('initial USB PIDs:', pids(), flush=True)
rc_d, out_d = run([FB, 'getvar', 'product'], timeout=15)
print('initial fastboot product:', rc_d, out_d.strip()[-80:], flush=True)
if 'kona' not in out_d:
    sys.exit('phone is not in ABL D00D fastboot (expected product: kona)')

rc, out = run([FB, 'flash', 'recovery', IMG], timeout=90)
print('flash recovery loader-ufs9.img rc=', rc, out[-200:], flush=True)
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
            print(f'v9 xnuloader up in {time.time()-t0:.1f}s: {out[-80:]}', flush=True)
            break
    time.sleep(3)

if not up:
    print('v9 xnuloader did NOT come up in 120s; final USB PIDs=', pids(), flush=True)
    sys.exit(2)

rc, out = run([PY, FL, 'flash', IMG, '../system.apfs', PAY], timeout=700, cwd=FLDIR)
with open(W + '/v9_flash_out.txt', 'w') as f:
    f.write(out)
print(f'v9 flash rc={rc} tail={out[-200:]!r}', flush=True)
if rc != 0:
    print('USB PIDs after failed flash:', pids(), flush=True)
    sys.exit(5)

for idx, wait_s in enumerate((10, 15, 20), 1):
    time.sleep(wait_s)
    lp = W + f'/v9_live{idx}.txt'
    rc, out = run([PY, FL, 'log', lp], timeout=180, cwd=FLDIR)
    print(f'v9 live log {idx} rc={rc} {out[-120:]!r}', flush=True)
    if os.path.exists(lp):
        txt = open(lp, 'rb').read().decode('utf-8', 'replace')
        print(f'  [sample {idx}] chars={len(txt)}', flush=True)
        ok = decode_hkd(txt)
        for ln in txt.splitlines():
            lo = ln.lower()
            if ('ufs:' in lo or 'var_store' in lo) and 'HKD' not in ln and 'firmware table' not in lo:
                print('  K:', ln[:220], flush=True)
        if ok:
            break
