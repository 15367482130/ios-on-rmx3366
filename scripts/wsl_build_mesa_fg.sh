#!/bin/bash
# Run the Mesa (AIR=1) build in the foreground; invoke this with a background PowerShell task.
R=/root/work/instantnoodle-xnu
B=$R/xnu-deps/build/mesa
mkdir -p $B/venv/bin
ln -sf /usr/bin/python3 $B/venv/bin/python3
rm -f $B/mesa-25.0.7.tar.xz
cd $R
echo "build start $(date)"
AIR=1 bash $R/tools/mk-mesa-j4.sh
echo "build rc=$? $(date)"