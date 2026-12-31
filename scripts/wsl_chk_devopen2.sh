#!/bin/bash
A=/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air
echo "--- struct rwa_function_constant in tree ---"
grep -rn 'struct rwa_function_constant {' /root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src | head
echo "--- rwa_device_open tail: find 'return device' ---"
awk 'NR>=3233 && NR<=3800 && /return device/ {print NR": "$0}' $A/air_vk.c | head
echo "--- includes in air_vk.c ---"
grep -n '^#include' $A/air_vk.c | head -30
echo "--- does air_vk.c already call pthread_create ---"
grep -n 'pthread_create' $A/air_vk.c | head