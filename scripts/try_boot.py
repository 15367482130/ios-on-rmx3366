import subprocess, sys, time, os

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1'
FB = r'C:\Users\79908\Desktop\fastboot工具\platform-tools\fastboot.exe'
img = sys.argv[1]
wait_s = float(sys.argv[2]) if len(sys.argv) > 2 else 35.0

def fb_devices():
    try:
        p = subprocess.run([FB, 'devices'], capture_output=True, text=True, timeout=10)
        return ' '.join(p.stdout.split())
    except Exception as e:
        return 'err:%s' % e

print('before:', fb_devices(), flush=True)
t0 = time.time()
p = subprocess.run([FB, 'boot', img], capture_output=True, text=True, timeout=180)
dt = time.time() - t0
print('fastboot boot rc=%d (%.1fs)' % (p.returncode, dt))
print('stdout:', p.stdout.strip().replace('\n', ' | '))
print('stderr:', p.stderr.strip().replace('\n', ' | '))

last = None
end = time.time() + wait_s
seen4ee0 = False
while time.time() < end:
    s = fb_devices()
    if s != last:
        print('%6.1fs devices: %s' % (time.time() - t0, s), flush=True)
        last = s
    if s and 'a3036ff3' not in s and 'xnuloader' in s.lower():
        seen4ee0 = True
        print('LOADER (xnuloader) APPEARED')
        break
    if s == '' and last is None:
        pass
    time.sleep(0.5)
print('final:', fb_devices())
print('seen_xnuloader=', seen4ee0)