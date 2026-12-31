#!/bin/bash
A=/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air
sed -n 100,115p $A/air_metal.h
echo "--- return device lines ---"
grep -n 'return device' $A/air_vk.c | head
LN=$(grep -n 'rwa_device_open(char \*why' $A/air_vk.c | cut -d: -f1)
echo "device_open at $LN"
awk -v s=$LN 'NR>s && /^}/ {print NR": "$0; exit}' $A/air_vk.c