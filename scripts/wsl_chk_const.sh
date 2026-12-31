#!/bin/bash
A=/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air
echo "--- struct rwa_function_constant ---"
grep -n -A12 'struct rwa_function_constant {' $A/air_vk.c | head -30
echo "--- constant_options ---"
sed -n 10300,10380p $A/air_vk.c
echo "--- metallib tools ---"
ls /root/work/instantnoodle-xnu/tools/ 2>/dev/null | head -30
ls /root/work/instantnoodle-xnu/tools/*.py 2>/dev/null | head