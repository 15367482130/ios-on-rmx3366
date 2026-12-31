import hashlib
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path('/root/work/instantnoodle-xnu/tools/nf/cell')
KERNEL = HERE.parents[2]
XNU = KERNEL / 'xnu-src/xnu-8796.121.2'
OBJ = XNU / 'BUILD/obj/DEVELOPMENT_ARM64_BCM2837'
BASE = HERE / 'base'
CXX = {'HKCellularQMUX': 'xnu/files/iokit/Kernel/HKCellularQMUX.cpp', 'cell_dt': 'tools/nf/cell/cell_dt.cpp',
       'MiniAppleKeyStore': 'xnu/files/iokit/Kernel/MiniAppleKeyStore.cpp'}
NEW = ['instantnoodle_cell', 'hk_mhi', 'cell_net', 'cell_dt', 'hk_tz', 'hk_keywrap']
UNITS = ['hk_qrtr_core', 'hk_qrtr_mhi', 'hk_abp_nas', 'hk_abp_nas_worker', 'hk_qmi_radio', 'modem_mhi', 'instantnoodle_modem',
         'modem_fat', 'modem_sahara', 'hk_qmi_loc', 'hk_qmux_frontend', 'HKCellularQMUX', 'hk_qmi', 'hk_wifi', 'kern_minimac', 'subr_log_stream',
         'hk_adsp', 'hk_sound', 'hk_mic', 'hk_speaker', 'instantnoodle_speaker', 'MiniAppleKeyStore']
DRIVER = ('instantnoodle_cell.c', 'cell_net.c', 'cell_net.h', 'hk_mhi.c', 'hk_mhi.h', 'cell_dt.cpp', 'hk_tz.c', 'hk_keywrap.c', 'hk_keywrap.h')
MAY_APPEND = {'hk_abp_nas', 'hk_abp_nas_worker', 'hk_qmux_frontend', 'HKCellularQMUX'} | set(NEW)


def run(*cmd, **kw):
    return subprocess.run(cmd, check=True, text=True, **kw)


def flags(path):
    return shlex.split(path.read_bytes().strip(b'\0\r\n ').decode().replace('((1024 * 256) / MCLBYTES)', '((1024*256)/MCLBYTES)'))


def main():
    root = Path(tempfile.mkdtemp(prefix='lkb-', dir='/root/work'))
    stage = root / 'stage'
    (root / 'candidate').mkdir()
    # the container's nf-tree had the repository's whole tools/nf/modem beside the base/overlay files;
    # copy that first, then base/overlay over it (base's older pinned files win, as in build.py)
    repo_modem = HERE.parent / 'modem'
    if repo_modem.is_dir():
        shutil.copytree(repo_modem, stage / 'tools/nf/modem')
    shutil.copytree(BASE, stage, dirs_exist_ok=True)
    # a few files the old xnu/files tree has that the pinned base did not carry
    for rel in ('bsd/dev/hk_qmi_loc.c',):
        src = KERNEL / 'xnu/files' / rel
        dst = stage / 'xnu/files' / rel
        if src.exists() and not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
    for p in (HERE / 'overlay').rglob('*'):
        if p.is_file():
            d = stage / p.relative_to(HERE / 'overlay')
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, d)
    (stage / 'tools/nf/cell').mkdir(parents=True, exist_ok=True)
    for name in DRIVER:
        shutil.copyfile(HERE / name, stage / 'tools/nf/cell' / name)

    bsd, io = OBJ / 'bsd/DEVELOPMENT', OBJ / 'iokit/DEVELOPMENT'
    fs = stage / 'xnu/files/bsd'
    paths = (OBJ / 'link.filelist').read_text().splitlines()
    dest = root / 'candidate'

    for name in UNITS + NEW:
        if name in CXX:
            wd, cc = io, flags(io / '.CXXFLAGS')
            cc[1:1] = ['-I', str(fs), '-I', str(OBJ / 'bsd'), '-I', str(stage / 'tools/nf/cell')]
            cc += flags(io / '.CFLAGS')[1:]
            src = stage / CXX[name]
        else:
            wd, cc = bsd, flags(bsd / '.CFLAGS')
            cc[1:1] = ['-I', str(fs), '-I', str(XNU / 'bsd/dev')]
            if name in NEW:
                where = stage / 'tools/nf/cell'
            elif name in ('modem_mhi', 'instantnoodle_modem', 'modem_fat', 'modem_sahara'):
                where = stage / 'tools/nf/modem'
            elif name in ('kern_minimac', 'subr_log_stream'):
                where = fs / 'kern'
            else:
                where = fs / 'dev'
            src = where / (name + '.c')
        unit = dest / (name + '.o')
        # if a source from xnu-src is wanted for touch tests, copy stage source
        run(*cc, '-c', str(src), '-o', str(unit), cwd=str(wd))
        old = str(wd / (name + '.o'))
        if old not in paths and name in CXX:
            old = str(wd / (name + '.cpo'))
        if old in paths:
            assert paths.count(old) == 1, old
            paths[paths.index(old)] = str(unit)
        else:
            paths.append(str(unit))

    # touch driver: built from the live xnu-src source (patched here), replacing its old object
    touch_src = XNU / 'bsd/dev/instantnoodle_touch.c'
    wd, cc = bsd, flags(bsd / '.CFLAGS')
    cc[1:1] = ['-I', str(fs), '-I', str(XNU / 'bsd/dev')]
    touch_unit = dest / 'instantnoodle_touch.o'
    run(*cc, '-c', str(touch_src), '-o', str(touch_unit), cwd=str(wd))
    touch_old = str(wd / 'instantnoodle_touch.o')
    assert paths.count(touch_old) == 1, touch_old
    paths[paths.index(touch_old)] = str(touch_unit)

    # GPU user client: built from live xnu-src HKGPU.cpp (GPU_PUSH_AGAIN_MS / flush policy)
    gpu_src = XNU / 'iokit/Kernel/HKGPU.cpp'
    wd, cc = io, flags(io / '.CXXFLAGS')
    cc[1:1] = ['-I', str(fs), '-I', str(OBJ / 'bsd'), '-I', str(XNU / 'bsd/dev'), '-I', str(XNU / 'iokit/Kernel')]
    cc += flags(io / '.CFLAGS')[1:]
    gpu_unit = dest / 'HKGPU.cpo'
    run(*cc, '-c', str(gpu_src), '-o', str(gpu_unit), cwd=str(wd))
    gpu_old = str(wd / 'HKGPU.cpo')
    assert paths.count(gpu_old) == 1, gpu_old
    paths[paths.index(gpu_old)] = str(gpu_unit)

    fl = dest / 'link.filelist'
    fl.write_text('\n'.join(paths) + '\n')
    ld = flags(OBJ / '.LDFLAGS')
    assert ld.pop() == '-lcc_kext'
    debug = dest / 'kernel.unstripped'
    run(*ld, '-filelist', str(fl), 'version.o', 'lastkerneldataconst.o', 'lastkernelconstructor.o', 'nonlto.o',
        '-o', str(debug), '-lcc_kext', '-lfirehose_kernel', '-lpthread_kext', cwd=str(OBJ))
    run('strip', '-S', str(debug), '-o', str(dest / 'candidate.mach'))
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('/root/work/itn-kernel-local.mach')
    shutil.copyfile(dest / 'candidate.mach', out)
    print('wrote', out, out.stat().st_size, 'root', root)


if __name__ == '__main__':
    main()
