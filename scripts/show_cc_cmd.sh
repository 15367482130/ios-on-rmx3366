#!/bin/bash
. /root/work/hackios/work/wsl_env.sh
R=/root/work/instantnoodle-xnu
cd "$R"
nix-shell --run "cd $R/xnu-src/xnu-8796.121.2/BUILD/obj/DEVELOPMENT_ARM64_BCM2837/iokit/DEVELOPMENT && make -n HKCellularQMUX.cpo" 2>&1 | tail -8
