#!/bin/bash
# Package the Metal pieces into the ramdisk: HKMetal.bundle (already staged in rd_extract/lib)
# + libhackiosair.dylib from the Mesa build -> rd_metal.apfs; copy to the Windows work dir.
set -e
SRC=/root/work/instantnoodle-xnu/xnu-deps/build/mesa/out/libhackiosair.dylib
STAGE=/root/work/stage
mkdir -p $STAGE
ls -la $SRC
cp $SRC $STAGE/libhackiosair.dylib
/usr/bin/llvm-install-name-tool-18 -id /redwood/lib/libhackiosair.dylib $STAGE/libhackiosair.dylib
echo "--- otool -L ---"
/usr/bin/llvm-otool-18 -L $STAGE/libhackiosair.dylib | head -12
echo "--- rwa exports ---"
/usr/bin/llvm-nm -gU $STAGE/libhackiosair.dylib | grep -c ' _rwa_'
R=/root/work/rd_extract
ls -la $R/lib/HKMetal.bundle
cp $STAGE/libhackiosair.dylib $R/lib/libhackiosair.dylib
chmod 755 $R/lib/libhackiosair.dylib $R/lib/HKMetal.bundle/HKMetal
chmod 644 $R/lib/HKMetal.bundle/Info.plist
chmod 755 $R/lib/HKMetal.bundle
ls -la $R/lib
cd /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs
python3 mkapfs.py -z --plain fw -o /root/work/rd_metal.apfs hackios=/root/work/rd_extract
ls -la /root/work/rd_metal.apfs
cp /root/work/rd_metal.apfs /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/rd_metal.apfs
python3 /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/verify_metal_ramdisk.py