#!/bin/bash
set -e
B=/root/work/instantnoodle-xnu/xnu-deps/build/mesa
export PATH=$B/venv/bin:/root/work/instantnoodle-xnu/xnu-deps/host/bin:$PATH
W=/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work
python3 $W/wsl_sampler3_patch.py
ninja -C $B/build-turnip -j3 > $W/turnip_build_dbg7.log 2>&1 || { tail -30 $W/turnip_build_dbg7.log; exit 1; }
tail -2 $W/turnip_build_dbg7.log
bash $W/wsl_turnip_finish.sh 2>&1 | tail -2
echo "=== HKMetal ==="
python3 $W/wsl_hkmetal_bundle_patch.py
SRC=/root/work/instantnoodle-xnu
OUT=/root/work/mtl_build
source $SRC/xnu-env.sh
cd $OUT
DYN="xnu-clang -arch arm64 -isysroot $THEOS/sdks/iPhoneOS16.5.sdk -O1"
$DYN -bundle -framework Foundation -framework IOKit -framework Metal -lobjc \
    -o obj/HKMetal src/hkmetal.m src/hkdrawable.m > $W/hkmetal_build_b15.log 2>&1 || { tail -30 $W/hkmetal_build_b15.log; exit 1; }
tail -5 $W/hkmetal_build_b15.log
ls -la obj/HKMetal
strings -a obj/HKMetal | grep -c 'bundle lookup #' || true
cp obj/HKMetal /root/work/rd_extract/lib/HKMetal.bundle/HKMetal
chmod 755 /root/work/rd_extract/lib/HKMetal.bundle/HKMetal
bash $W/wsl_make_rd_vk.sh 2>&1 | tail -2