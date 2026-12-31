#!/bin/bash
M=/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7
F=$M/src/compiler/air/air_vk.c
sed -n '1770,1815p' $F
echo ====open_device_sig====
sed -n '3060,3090p' $F
echo ====end_open====
grep -n 'return device;' $F | head