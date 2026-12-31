#!/bin/bash
M=/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7
sed -n '12483,12500p' $M/src/compiler/air/air_vk.c
grep -n 'AIRDBG CP' $M/src/compiler/air/air_to_nir.c | head -3