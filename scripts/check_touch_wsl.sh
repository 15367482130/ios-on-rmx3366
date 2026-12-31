#!/bin/bash
R=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2
echo "=== instantnoodle_touch.c supply lines ==="
grep -n -E "ldoc11|ldoa13|ldo11|3008|2800" "$R/bsd/dev/instantnoodle_touch.c" | head -10
echo "=== hk_input.c node lines ==="
grep -n -E "hakios-touch|hk-touch|devfs_make_node|hk_input_init" "$R/bsd/dev/hk_input.c" | head -15
ls -la "$R/bsd/dev/instantnoodle_touch.c" "$R/bsd/dev/hk_input.c"
