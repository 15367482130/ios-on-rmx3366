import os, subprocess, sys, time, re

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
IMG = W + r'/loader-ufs10.img'
PAY = W + r'/itn-ufs10-diag.bin'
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
    0: 'head_magic', 1: 'ImageBase', 2: 'd0_ctx_ptr', 3: 'GetCardInfo_ret',
    4: 'epilogue_a928_ret', 5: 'epilogue_a328_ret', 6: 'hc_bNumberLU_and_flags', 7: 'LU0..7_bLUEnable',
    8: 'LUN0_ctx_ptr', 9: 'LUN0_UEFI_Handle', 10: 'LUN1_ctx_ptr', 11: 'RPMB_ctx_ptr',
    12: 'cardInfo_packed', 13: 'LUN0..7_has_ctx_mask', 14: 'preCC_LocateBlockIo_status', 15: 'preCC_BlockIo_cnt',
    16: 'CC_per_handle_OR_status', 17: 'CC_fail_cnt|call_cnt', 18: 'CC_global_status',
    19: 'postCC_LocateBlockIo_status', 20: 'postCC_BlockIo_cnt', 21: 'valid_bio_cnt|raw_cnt',
    22: 'raw0_block_size', 23: 'raw0_last_block', 24: 'raw0_removable|readonly<<8',
    25: 'LocatePartInfo_status', 26: 'PartInfo_count', 27: 'gpt_type2_cnt|darwin_found<<32',
    28: 'darwin_start_lba', 29: 'darwin_end_lba', 30: 'darwin_uniq_first8',
    31: 'err_ring_total|head', 32: 'err_codes[0,1]', 33: 'err_codes[2,3]', 34: 'err_codes[4,5]', 35: 'err_code[6]',
    41: 'Cave1_a328_first_ret', 42: 'Cave1_a928_first_ret', 43: 'tail_magic',
}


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
            print(f'  [{idx:02d}] {lbl}: {slots[idx]:#x} ({slots[idx]})', flush=True)
    if 32 in slots:
        codes = []
        for s in (32, 33, 34):
            codes.append(slots[s] & 0xffffffff)
            codes.append((slots[s] >> 32) & 0xffffffff)
        if 35 in slots:
            codes.append(slots[35] & 0xffffffff)
        print('  -> error ring 7 codes:', [hex(c) for c in codes], flush=True)
    return True


print('initial USB PIDs:', pids(), flush=True)
rc_d, out_d = run([FB, 'getvar', 'product'], timeout=15)
print('initial fastboot product:', rc_d, out_d.strip()[-80:], flush=True)
if 'kona' not in out_d:
    sys.exit('phone is not in ABL D00D fastboot (expected product: kona)')

rc, out = run([FB, 'flash', 'recovery', IMG], timeout=90)
print('flash recovery loader-ufs10.img rc=', rc, out[-160:], flush=True)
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
            print(f'v10 xnuloader up in {time.time()-t0:.1f}s: {out[-80:]}', flush=True)
            break
    time.sleep(3)

if not up:
    print('v10 xnuloader did NOT come up in 120s; final USB PIDs=', pids(), flush=True)
    sys.exit(2)

rc, out = run([PY, FL, 'flash', IMG, '../system.apfs', PAY], timeout=700, cwd=FLDIR)
with open(W + '/v10_flash_out.txt', 'w') as f:
    f.write(out)
print(f'v10 flash rc={rc} tail={out[-200:]!r}', flush=True)
if rc != 0:
    print('USB PIDs after failed flash:', pids(), flush=True)
    sys.exit(5)

for idx, wait_s in enumerate((10, 15, 20), 1):
    time.sleep(wait_s)
    lp = W + f'/v10_live{idx}.txt'
    rc, out = run([PY, FL, 'log', lp], timeout=180, cwd=FLDIR)
    print(f'v10 live log {idx} rc={rc} {out[-120:]!r}', flush=True)
    if os.path.exists(lp):
        txt = open(lp, 'rb').read().decode('utf-8', 'replace')
        print(f'  [sample {idx}] chars={len(txt)}', flush=True)
        decode_hkd(txt)
        for ln in txt.splitlines():
            lo = ln.lower()
            if ('ufs' in lo or 'var_store' in lo or 'darwin' in lo or 'rufs' in lo or 'takes writes' in lo) and 'HKD' not in ln and 'firmware table' not in lo:
                print('  K:', ln[:220], flush=True)
        if 'HKD found_pa' in txt:
            break
