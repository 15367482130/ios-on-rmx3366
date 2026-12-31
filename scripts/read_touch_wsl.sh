#!/bin/bash
R=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2
echo "=== touch supply 685..710 ==="
sed -n '685,710p' "$R/bsd/dev/instantnoodle_touch.c"
echo "=== hk_input_init 225..250 ==="
sed -n '225,250p' "$R/bsd/dev/hk_input.c"
