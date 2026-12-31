#!/bin/bash
F=/root/work/mtl_build/src/hkmetal.m
grep -n 'hk_say_traps' $F | head
echo ====
S=$(grep -n '^hk_say_traps(void)' $F | cut -d: -f1)
sed -n "$((S-2)),$((S+30))p" $F