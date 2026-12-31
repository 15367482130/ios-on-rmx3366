#!/bin/bash
# Build libhackiosmetal.dylib + stage HKMetal.bundle into the ramdisk extract tree
set -e
SRC=/root/work/instantnoodle-xnu
OUT=/root/work/mtl_build
source $SRC/xnu-env.sh
cd $OUT
DYN="xnu-clang -arch arm64 -isysroot $THEOS/sdks/iPhoneOS16.5.sdk -O1"
echo "--- libhackiosmetal.dylib ---"
$DYN -dynamiclib -install_name /redwood/lib/libhackiosmetal.dylib -framework Foundation -framework IOKit -framework Metal -lobjc -o obj/libhackiosmetal.dylib src/hkmetal.m src/hkdrawable.m 2>&1 | tail -5
ls -la obj/
echo "--- stage bundle ---"
B=/root/work/rd_extract/lib/HKMetal.bundle
mkdir -p $B
cp obj/HKMetal $B/HKMetal
chmod 755 $B/HKMetal
cp src/metal_plugin.plist $B/Info.plist
chmod 644 $B/Info.plist
ls -la $B
echo "--- payload parts ---"
ls -la /root/work/payload_exp/
echo "--- rd_extract size ---"
du -sb /root/work/rd_extract
cat /root/work/mkmesa.log 2>/dev/null | tail -3