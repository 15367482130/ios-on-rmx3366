#!/bin/bash
A=/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air
sed -n 12680,12760p $A/air_vk.c
echo "=================="
sed -n 12860,12960p $A/air_vk.c
echo "==== hkmetal call ===="
grep -n 'rwa_compute_create' /root/work/mtl_build/src/hkmetal.m | head