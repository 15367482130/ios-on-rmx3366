#!/bin/bash
A=/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air
echo "--- air_metallib.h ---"
ls $A/*.h; sed -n 1,80p $A/air_metallib.c 2>/dev/null | head -60
echo "--- who uses air_metallib ---"
grep -rn 'air_metallib\|metallib_' /root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src --include=*.c --include=*.h | grep -v 'air_metallib.c' | head -20
echo "--- hkmetal bitcode/size source ---"
grep -n 'bitcode\|metallib' /root/work/mtl_build/src/hkmetal.m | head -40