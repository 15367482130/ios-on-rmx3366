#!/bin/bash
for d in /root/work/sysroot_full/System/Library/Frameworks/VideoToolbox.framework \
         /root/work/sysroot_full/System/Library/PrivateFrameworks/CMPhoto.framework \
         /root/work/sysroot_full/System/Library/Frameworks/Metal.framework \
         /root/work/sysroot_full/System/Library/PrivateFrameworks/WallpaperKit.framework \
         /root/work/sysroot_full/System/Library/PrivateFrameworks/PosterKit.framework \
         /root/work/sysroot_full/System/Library/PrivateFrameworks/MediaToolbox.framework; do
  echo "== $d : $(ls $d 2>/dev/null | wc -l) entries, Resources: $(ls $d/Resources 2>/dev/null | wc -l)"
done