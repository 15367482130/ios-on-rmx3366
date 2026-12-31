#!/bin/bash
set -e
R=/root/work/instantnoodle-xnu
cd "$R/xnu/files"
missing=0
while IFS= read -r -d '' f; do
    rel=${f#./}
    if [ ! -e "$R/xnu-src/xnu-8796.121.2/$rel" ]; then
        echo "MISSING: $rel"
        mkdir -p "$R/xnu-src/xnu-8796.121.2/$(dirname "$rel")"
        cp -a "$rel" "$R/xnu-src/xnu-8796.121.2/$rel"
        missing=$((missing+1))
    fi
done < <(find . -type f -print0)
echo "restored $missing files"
. /root/work/hackios/work/wsl_env.sh
cd "$R"
nix-shell --run './xnu-build.sh -j4 -k' > /tmp/xnu_build.log 2>&1 || true
echo '--- errors ---'
grep -n -i -E 'error:|Error [0-9]|undefined reference|No such file' /tmp/xnu_build.log | head -30
echo '--- tail ---'
tail -8 /tmp/xnu_build.log
