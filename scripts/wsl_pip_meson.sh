#!/bin/bash
set -x
python3 -m pip install --break-system-packages -q meson mako pyyaml packaging 2>&1 | tail -5
which meson
meson --version
python3 -c "import mako, yaml, packaging; print('py deps ok')"
command -v patch make awk sed xz tar llvm-ranlib; ls /usr/bin/llvm-ranlib* 2>&1