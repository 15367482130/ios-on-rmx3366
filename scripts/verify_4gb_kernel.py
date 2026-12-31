import subprocess, re

BIN = '/root/theos/toolchain/linux/iphone/bin'
M = '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/mach-native-write'
nm = subprocess.check_output([BIN + '/llvm-nm', M], text=True)


def sym_addr(name):
    for ln in nm.splitlines():
        if ln.endswith(' ' + name):
            return int(ln.split()[0], 16)
    raise RuntimeError('sym not found ' + name)


a_ufs = sym_addr('_hk_ufs_init')
out = subprocess.check_output([BIN + '/llvm-objdump', '-d', '--start-address=' + hex(a_ufs), '--stop-address=' + hex(a_ufs + 0x3000), M], text=True)
lines = out.splitlines()
for i, l in enumerate(lines):
    if 'kmem_alloc_contig_guard' in l:
        print('--- call kmem_alloc_contig_guard context ---')
        for x in lines[max(0, i - 10):i + 3]:
            print(x)

a_sw = sym_addr('_ufshc_switch_in')
out2 = subprocess.check_output([BIN + '/llvm-objdump', '-d', '--start-address=' + hex(a_sw), '--stop-address=' + hex(a_sw + 8192), M], text=True)
syms = set()
ins_cnt = 0
for l in out2.splitlines():
    if '<_ufshc_switch_in>:' in l:
        inside = True
    elif re.search(r'<[^>]+>:$', l.strip()) and '<_ufshc_switch_in>:' not in l and ins_cnt > 10:
        break
    if re.search(r':\s+[0-9a-f ]+\s+\S', l):
        ins_cnt += 1
    if ins_cnt and re.search(r'\sbl\s', l):
        m = re.search(r'<([^>]+)>', l)
        if m:
            syms.add(m.group(1))
print('switch_in bl count symbols checked; forbidden map/alloc:', [s for s in syms if 'map' in s.lower() or 'alloc' in s.lower()])
