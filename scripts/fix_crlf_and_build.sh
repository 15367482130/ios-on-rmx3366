#!/bin/bash
set -e
R=/root/work/instantnoodle-xnu
find "$R/xnu-src/xnu-8796.121.2" "$R/xnu/files" -type f \
    \( -name '*.c' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' -o -name '*.cxx' \
       -o -name '*.py' -o -name '*.inc' -o -name '*.s' -o -name '*.S' \
       -o -name '*.pl' -o -name '*.sh' -o -name '*.mk' -o -name 'Makefile' -o -name '*.txt' \) \
    -exec sed -i 's/\r$//' {} +
echo "CRLF stripped"
. /root/work/hackios/work/wsl_env.sh
cd "$R"
nix-shell --run './xnu-build.sh -j4 -k' > /tmp/xnu_build.log 2>&1 || true
echo '--- errors ---'
grep -n -i -E 'error:|Error [0-9]|undefined reference|No such file' /tmp/xnu_build.log | head -30
echo '--- tail ---'
tail -10 /tmp/xnu_build.log
