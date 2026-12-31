#!/bin/bash
M=/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c
S=$(grep -n 'static int rk_readstr' $M | cut -d: -f1)
E=$(grep -n 'rk_sampler_start(void)' $M | cut -d: -f1)
echo "start=$S end=$E"
sed -n "$((S+35)),$((E+20))p" $M