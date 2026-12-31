#!/bin/bash
A=/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air
echo "--- device_open rk ---"
grep -n 'device_open enter' $A/air_vk.c
echo "--- around ---"
LN=$(grep -n 'device_open enter' $A/air_vk.c | cut -d: -f1 | head -1)
sed -n "$((LN-40)),$((LN+60))p" $A/air_vk.c
echo "--- metallib structs ---"
sed -n 20,60p $A/nir_air.h
echo "--- rwa_function_constant struct ---"
grep -rn -A10 'struct rwa_function_constant' /root/work/mtl_build/src/hkmetal.m | head -30