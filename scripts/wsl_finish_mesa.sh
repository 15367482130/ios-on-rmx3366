#!/bin/bash
# Continue mk-mesa.sh after air_metal.h's missing <stdbool.h> (C11 has no bool keyword).
set -e
R=/root/work/instantnoodle-xnu
B=$R/xnu-deps/build/mesa
source $R/xnu-env.sh
export PATH=$B/venv/bin:$PATH
H=$B/mesa-25.0.7/src/compiler/air/air_metal.h
grep -q 'stdbool.h' $H || sed -i 's|#include <stdint.h>|#include <stdint.h>\n#include <stdbool.h>|' $H
grep -n 'stdbool' $H
cd $B
ninja -C build-softpipe-freedreno -j4 src/gallium/drivers/freedreno/libhackiosair.dylib >> ninja.log
tail -2 ninja.log
llvm-strip -x -o out/libhackiosair.dylib build-softpipe-freedreno/src/gallium/drivers/freedreno/libhackiosair.dylib
install_name_tool -id /hackios/lib/libhackiosair.dylib out/libhackiosair.dylib
ls -la out/
echo "rwa exports: $(nm -gU out/libhackiosair.dylib | grep -c ' _rwa_')"
cat $R/tools/mesa/air/* | sha256sum > out/built-from-air
llvm-strip -x -o out/libOSMesa.8.dylib build-softpipe-freedreno/src/gallium/targets/osmesa/libOSMesa.8.dylib
install_name_tool -id /hackios/lib/libOSMesa.8.dylib out/libOSMesa.8.dylib
nm -gU out/libOSMesa.8.dylib | awk '$3 ~ /^_gl/ { print substr($3, 2) }' > out/exported-gl.txt
cp mesa-25.0.7/src/mapi/glapi/registry/gl.xml out/gl.xml
cat $R/tools/mesa/*.patch $R/tools/mesa/hackios-drm/* | sha256sum > out/built-from
ls -la out/
sha256sum out/libhackiosair.dylib out/libOSMesa.8.dylib