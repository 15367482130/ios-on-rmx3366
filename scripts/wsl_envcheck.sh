#!/bin/bash
cd /root/work/instantnoodle-xnu
echo "--- xnu-env.sh ---"
cat xnu-env.sh
echo "--- tools ---"
for t in bison flex llvm-ar llvm-strip llvm-nm nm install_name_tool ldid curl wget git make cmake pkg-config python3; do printf "%-20s %s\n" "$t" "$(command -v $t || echo MISSING)"; done
echo "--- python venv/ensurepip ---"
python3 -c "import venv; print('venv ok')" 2>&1
python3 -c "import ensurepip; print('ensurepip ok')" 2>&1
ls /usr/bin/llvm-ar* /usr/bin/llvm-strip* 2>&1 | head
echo "--- uv ---"
command -v uv; ls ~/.local/bin 2>/dev/null | head
echo "--- net ---"
timeout 20 curl -sI https://archive.mesa3d.org/mesa-25.0.7.tar.xz 2>&1 | head -5
echo "rc=$?"
echo "--- os ---"
cat /etc/os-release | head -3