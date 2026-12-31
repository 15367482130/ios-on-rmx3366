#!/bin/bash
A=/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air
echo "--- rwa_ exported names in air_vk.c ---"
grep -n '^rwa_[a-z_]*(|^rwa_[a-z_]*(' $A/air_vk.c | head -40
grep -n 'RWA_EXPORT\|__attribute__((visibility' $A/air_vk.c | head
echo "--- metallib mentions ---"
grep -n 'metallib\|air_metallib\|air_module' $A/air_vk.c | head -40
echo "--- symbols exported by dylib ---"
nm -gU /root/work/stage/libvulkan_freedreno.dylib 2>/dev/null | grep -i 'rwa_\|air_\|metal' | head -40
echo "--- how hkmetal calls ---"
grep -n 'rwa_\|metallib' /root/work/mtl_build/src/hkmetal.m | head -40