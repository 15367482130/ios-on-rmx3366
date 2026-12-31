import subprocess, re

BIN = '/root/theos/toolchain/linux/iphone/bin'
M = '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/mach-native-write'
nm = subprocess.check_output([BIN + '/llvm-nm', M], text=True)
addr = None
for ln in nm.splitlines():
    if ln.endswith(' _ufshc_switch_in'):
        addr = int(ln.split()[0], 16)
assert addr
out = subprocess.check_output([BIN + '/llvm-objdump', '-d', '--start-address=' + hex(addr), '--stop-address=' + hex(addr + 8192), M], text=True)
lines = out.splitlines()
calls = []
inside = False
count_ins = 0
for l in lines:
    if '<_ufshc_switch_in>:' in l:
        inside = True
    elif inside and re.search(r'<[^>]+>:$', l.strip()):
        break
    if inside and re.search(r':\s+[0-9a-f ]+\s+\S', l):
        count_ins += 1
    if inside and re.search(r'\sbl\s', l):
        calls.append(l.strip())
print(f'ufshc_switch_in at {addr:#x}, decoded instructions={count_ins}, bl calls={len(calls)}')
syms = set()
for c in calls:
    m = re.search(r'<([^>]+)>', c)
    syms.add(m.group(1) if m else c.split()[-1])
print('unique bl targets:', sorted(syms))
bad = [s for s in syms if any(k in s.lower() for k in ('map', 'zalloc', 'kalloc', 'alloc', 'kvtophys', 'vm_', 'pmap', 'lck_'))]
print('forbidden alloc/map/lock calls inside ufshc_switch_in:', bad)
