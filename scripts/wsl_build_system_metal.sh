#!/bin/bash
# Add the four Apple shader libraries (from the iOS 16.5 rootfs) to the system tree,
# regenerate the manifest lines for them, and rebuild system.apfs with mkapfs.py -z.
set -e
M=/root/work/metallibs
S=/root/work/sysroot_full
MAN=/root/work/system_full.manifest
for rel in \
  System/Library/Frameworks/QuartzCore.framework/default.metallib \
  System/Library/PrivateFrameworks/AppleCVAPhoto.framework/Resources/cvadepth-iOS.metallib \
  System/Library/Frameworks/MetalPerformanceShaders.framework/Frameworks/MPSCore.framework/default.metallib \
  System/Library/Frameworks/MetalPerformanceShaders.framework/Frameworks/MPSImage.framework/default.metallib ; do
  mkdir -p "$S/$(dirname $rel)"
  cp "$M/$rel" "$S/$rel"
  chmod 644 "$S/$rel"
  grep -qF "	$rel" $MAN || printf '100644\t0\t0\t%s\n' "$rel" >> $MAN
  ls -la "$S/$rel"
done
echo "manifest lines: $(wc -l < $MAN)"
cd /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs
time python3 mkapfs.py -z -o /root/work/system_metal.apfs System=$S,manifest=$MAN
ls -la /root/work/system_metal.apfs