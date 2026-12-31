#!/bin/bash
B=/root/work/instantnoodle-xnu/xnu-deps/build/mesa
cd $B || exit 1
export PATH=$B/venv/bin:/root/work/instantnoodle-xnu/xnu-deps/host/bin:/usr/bin:/bin:$PATH
ninja -C build-turnip -j3 2>&1 | tail -40
rc=${PIPESTATUS[0]}
echo "ninja rc=$rc"
ls -la build-turnip/src/freedreno/vulkan/ | grep -i vulkan || true
exit $rc