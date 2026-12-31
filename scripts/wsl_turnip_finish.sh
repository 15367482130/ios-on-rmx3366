#!/bin/bash
set -e
B=/root/work/instantnoodle-xnu/xnu-deps/build/mesa
SRC=$B/build-turnip/src/freedreno/vulkan/libvulkan_freedreno.dylib
mkdir -p /root/work/stage
echo "--- before ---"
llvm-otool-18 -D $SRC | head -5
llvm-otool-18 -L $SRC
ls -la $SRC
llvm-strip -x -o /root/work/stage/libvulkan_freedreno.dylib $SRC
llvm-install-name-tool-18 -id /redwood/lib/libvulkan_freedreno.dylib /root/work/stage/libvulkan_freedreno.dylib
chmod 755 /root/work/stage/libvulkan_freedreno.dylib
echo "--- after ---"
llvm-otool-18 -D /root/work/stage/libvulkan_freedreno.dylib | head -5
llvm-otool-18 -L /root/work/stage/libvulkan_freedreno.dylib
ls -la /root/work/stage/libvulkan_freedreno.dylib
sha256sum /root/work/stage/libvulkan_freedreno.dylib
echo "--- exports ---"
llvm-nm -gU /root/work/stage/libvulkan_freedreno.dylib | awk '{print $3}' | grep -c '^_rwa_'
llvm-nm -gU /root/work/stage/libvulkan_freedreno.dylib | awk '{print $3}' | grep -v '^_rwa_' | head -10