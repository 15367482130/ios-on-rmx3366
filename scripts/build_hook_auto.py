import re, struct, subprocess, sys, os
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

W = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work'
ZIG = os.path.join(W, 'zigtool', 'zig-windows-x86_64-0.13.0', 'zig.exe')
CSRC = os.path.join(W, 'hkos_fallback_patch.c')
OBJ = os.path.join(W, 'hook.obj')
EFI = os.path.join(W, 'hook.efi')
env = dict(os.environ, MSYS_NO_PATHCONV='1')

def build():
    r = subprocess.run([ZIG, 'cc', '--target=aarch64-windows-gnu',
        '-Xclang', '-target-feature', '-Xclang', '+el3',
        '-ffreestanding', '-fno-builtin', '-fno-stack-protector', '-fshort-wchar',
        '-mgeneral-regs-only', '-Os', '-fno-asynchronous-unwind-tables', '-fno-unwind-tables',
        '-c', CSRC, '-o', OBJ], cwd=W, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[:2000]); sys.exit(1)
    r = subprocess.run([ZIG, 'lld-link', '/subsystem:efi_application', '/entry:hkos_gpt_fallback',
        '/nodefaultlib', '/base:0xA176F000', '/merge:.rdata=.text', '/merge:.data=.text',
        '/out:' + EFI, OBJ], cwd=W, env=env, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[:2000]); sys.exit(1)
    b = open(EFI, 'rb').read()
    e = struct.unpack_from('<I', b, 0x3c)[0]
    co = e + 4
    n = struct.unpack_from('<H', b, co + 2)[0]
    osz = struct.unpack_from('<H', b, co + 16)[0]
    opt = co + 20
    vs, va, rs, rp = struct.unpack_from('<IIII', b, opt + osz + 8)
    assert n == 1 and va == 0x1000
    code = b[rp:rp + rs]
    adr_vas = [i.address for i in Cs(CS_ARCH_ARM64, CS_MODE_ARM).disasm(code, 0xa1770000)
               if i.mnemonic == 'adr']
    assert len(adr_vas) == 1, adr_vas
    return adr_vas[0], vs, rs

src = open(CSRC, encoding='utf-8').read()
for it in range(6):
    va, vs, rs = build()
    m = re.search(r'#define HKOS_ENTRY_VA\s+(0x[0-9a-fA-F]+)ULL', src)
    cur = int(m.group(1), 16)
    print(f'iter {it}: adr VA={va:#x}, macro={cur:#x}, .text vsize={vs:#x} rsize={rs:#x}')
    if va == cur:
        print('slide anchor converged')
        break
    src = src[:m.start(1)] + hex(va) + src[m.end(1):]
    open(CSRC, 'w', encoding='utf-8').write(src)
else:
    sys.exit('slide anchor did not converge')

for script in ('build_loader_hook.efi.py', 'mk_hdrsize_pack.py'):
    r = subprocess.run([sys.executable, script], cwd=W, capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode:
        print(r.stderr[:1000]); sys.exit(1)
