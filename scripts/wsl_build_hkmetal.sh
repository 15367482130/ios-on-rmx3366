#!/bin/bash
# Build the HKMetal bundle + libhackiosmetal.dylib from the upstream source snapshot,
# retargeted from /hackios to /redwood (the RMX3366 image's mount point).
set -e
SRC=/root/work/instantnoodle-xnu
OUT=/root/work/mtl_build
rm -rf $OUT
mkdir -p $OUT/src $OUT/obj
cp -r $SRC/userland/src/* $OUT/src/
cp $SRC/userland/*.plist $OUT/ 2>/dev/null || true
ls $OUT/src | head -50
ls $OUT/src/metal_plugin.plist 2>/dev/null || echo "no metal_plugin.plist in src"
cd $OUT
# retarget paths
grep -rl '/hackios/' src | head -20
sed -i 's|/hackios/|/redwood/|g' $(grep -rl '/hackios/' src)
source $SRC/xnu-env.sh
DYN="xnu-clang -arch arm64 -isysroot $THEOS/sdks/iPhoneOS16.5.sdk -O1"
echo "--- compile HKMetal bundle ---"
$DYN -bundle -framework Foundation -framework IOKit -framework Metal -lobjc \
    -o obj/HKMetal src/hkmetal.m src/hkdrawable.m -v 2>&1 | tail -30 || true
ls -la obj/