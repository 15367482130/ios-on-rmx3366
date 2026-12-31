#!/bin/bash
set -e
cd /root/work/instantnoodle-xnu/xnu-deps/host/bin
for f in *; do
    if [ -f "$f" ] && [ "$(head -c 2 "$f")" = '#!' ]; then
        sed -i 's/\r$//' "$f"
        echo "fixed $f"
    fi
done
. /root/work/hackios/work/wsl_env.sh
cd /root/work/instantnoodle-xnu
bash xnu-deps/setup.sh --stage2 2>&1 | tail -25
