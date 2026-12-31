#!/bin/bash
set -e
echo "0xa8 0x05 0x80 0x52" | /root/theos/toolchain/linux/iphone/bin/llvm-mc -triple arm64-apple-ios --disassemble 2>/dev/null | head -3 || true
B=/root/work/instantnoodle-xnu/xnu-deps/build/mesa
export PATH=$B/venv/bin:/root/work/instantnoodle-xnu/xnu-deps/host/bin:$PATH
W=/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work
python3 $W/wsl_disable_ctor_patch.py
ninja -C $B/build-turnip -j3 > $W/turnip_build_dbg28.log 2>&1 || { tail -40 $W/turnip_build_dbg28.log; exit 1; }
tail -1 $W/turnip_build_dbg28.log
bash $W/wsl_turnip_finish.sh 2>&1 | tail -2
bash $W/wsl_make_rd_vk.sh 2>&1 | tail -2
# rebuild system image with patched launchd
cd /root/work
time python3 $W/upstream/tools/apfs/mkapfs.py -z -o /root/work/system_metal.apfs System=/root/work/sysroot_full,manifest=/root/work/system_full.manifest > $W/mkapfs_b39.log 2>&1
tail -2 $W/mkapfs_b39.log
ls -la /root/work/system_metal.apfs
cp /root/work/system_metal.apfs $W/system_metal.apfs
ls -la $W/system_metal.apfs