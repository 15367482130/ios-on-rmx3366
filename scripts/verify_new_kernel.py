import subprocess, sys

BIN = '/root/theos/toolchain/linux/iphone/bin'
M = sys.argv[1]
nm = subprocess.check_output([BIN + '/llvm-nm', M], text=True)
addr = None
for ln in nm.splitlines():
    if ln.endswith(' _ufshc_switch_in'):
        addr = int(ln.split()[0], 16)
print('ufshc_switch_in at', hex(addr) if addr else None)
out = subprocess.check_output([BIN + '/llvm-objdump', '-d', '--start-address=' + hex(addr), '--stop-address=' + hex(addr + 0x2000), M], text=True)
lines = out.splitlines()
hits = 0
for idx, l in enumerate(lines):
    if '#0x24' in l and ('ldr' in l or 'ld' in l):
        hits += 1
        if hits <= 2:
            print('--- ldr #0x24 at line', idx)
            for x in lines[max(0, idx - 6):min(len(lines), idx + 110)]:
                print(x)
print('done hits', hits)
