#!/bin/bash
cd /root/work/instantnoodle-xnu || exit 1
M=xnu-deps/build/mesa/mesa-25.0.7
echo "tree=$M"
P=$(cat tools/mesa/*.patch | sha256sum | cut -d' ' -f1)
echo "patches_now=$P"
echo "patches_tree=$(cat $M/.redwood-patches 2>/dev/null)"
echo "--- exports ---"
cat $M/src/freedreno/vulkan/tu_hackios_exports.txt
echo "--- rwa_buffer_busy/vk_memory in tree ---"
grep -rn 'rwa_buffer_busy\|rwa_vk_memory' $M/src/freedreno/vulkan/ | head -5
echo "--- turnip-hk-bos.patch ---"
cat tools/mesa/turnip-hk-bos.patch
echo "--- hackios-drm ---"
ls -la tools/mesa/hackios-drm/
grep -rn 'HK_DRM_SYNCOBJ' tools/mesa/hackios-drm/ $M/src/freedreno/vulkan/meson.build tools/mesa/turnip-darwin.patch | head -10
echo "--- current build dirs ---"
ls -d xnu-deps/build/mesa/build-* 2>/dev/null
echo "--- air_vk.c lines ---"
wc -l $M/src/compiler/air/air_vk.c
echo "--- glslang ---"
which glslangValidator || echo no-glslangValidator
which glslang || echo no-glslang
dpkg -l | grep -i glslang || true