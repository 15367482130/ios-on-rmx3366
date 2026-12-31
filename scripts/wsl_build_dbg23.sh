#!/bin/bash
set -e
B=/root/work/instantnoodle-xnu/xnu-deps/build/mesa
export PATH=$B/venv/bin:/root/work/instantnoodle-xnu/xnu-deps/host/bin:$PATH
W=/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work
python3 $W/wsl_early_sampler_patch.py
ninja -C $B/build-turnip -j3 > $W/turnip_build_dbg21.log 2>&1 || { tail -40 $W/turnip_build_dbg21.log; exit 1; }
tail -1 $W/turnip_build_dbg21.log
bash $W/wsl_turnip_finish.sh 2>&1 | tail -2
bash $W/wsl_make_rd_vk.sh 2>&1 | tail -2