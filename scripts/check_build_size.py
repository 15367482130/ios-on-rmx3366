import struct, subprocess, os, sys

ZIG = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/zigtool/zig-windows-x86_64-0.13.0/zig.exe'
BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work'
env = dict(os.environ, MSYS_NO_PATHCONV='1')

def peinfo(path):
    b = open(path, 'rb').read()
    e = struct.unpack_from('<I', b, 0x3c)[0]
    co = e + 4
    n = struct.unpack_from('<H', b, co + 2)[0]
    osz = struct.unpack_from('<H', b, co + 16)[0]
    opt = co + 20
    out = [f'len={len(b)} SizeOfImage={struct.unpack_from("<I", b, opt + 56)[0]:#x}']
    for i in range(n):
        o = opt + osz + i * 40
        nm = b[o:o + 8].rstrip(b'\0').decode()
        vs, va, rs, rp = struct.unpack_from('<IIII', b, o + 8)
        if nm in ('.text', '.rdata'):
            out.append(f'{nm}={vs:#x}')
    return ' '.join(out)

for src in sys.argv[1:]:
    obj = os.path.join(BASE, 'mi_build', 'tmp.obj')
    efi = os.path.join(BASE, 'mi_build', 'tmp.efi')
    cmd = [ZIG, 'cc', '--target=aarch64-windows-gnu', '-Xclang', '-target-feature', '-Xclang', '+el3',
           '-ffreestanding', '-fno-builtin', '-fno-stack-protector', '-fshort-wchar',
           '-mgeneral-regs-only', '-Os', '-fno-asynchronous-unwind-tables', '-fno-unwind-tables',
           '-DLOADER_UMI', '-Imi_build', '-Iumi-fixes/devices/xiaomi-mi-10/loader',
           '-Iumi-fixes/xnuloader', '-c', src, '-o', obj]
    r = subprocess.run(cmd, cwd=BASE, capture_output=True, text=True)
    errs = [l for l in r.stderr.splitlines() if 'error:' in l]
    if errs:
        print(src, 'COMPILE ERR:', errs[:3])
        continue
    r = subprocess.run([ZIG, 'lld-link', '/subsystem:efi_application', '/entry:efi_main',
                        '/nodefaultlib', '/base:0xA1000000', '/out:' + efi, obj],
                       cwd=BASE, env=env, capture_output=True, text=True)
    print(src, '->', peinfo(efi))
    os.remove(obj)
    os.remove(efi)
