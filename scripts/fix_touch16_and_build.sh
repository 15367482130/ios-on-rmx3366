#!/bin/bash
set -e
R=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2
python3 - << 'EOF'
R = '/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2'
p = R + '/bsd/dev/instantnoodle_touch.c'
s = open(p).read()

old_def = '#define PANEL_W                 1080\n#define PANEL_H                 2400'
new_def = '#define PANEL_W                 8640\n#define PANEL_H                 19200'
assert old_def in s
s = s.replace(old_def, new_def, 1)

old_xy = '\tx = (uint32_t)ev[1] << 4 | ev[3] >> 4;\n\ty = (uint32_t)ev[2] << 4 | (ev[3] & 0xf);'
new_xy = '\tx = (uint32_t)ev[1] | ((uint32_t)ev[2] << 8);\n\ty = (uint32_t)ev[3] | ((uint32_t)ev[4] << 8);'
assert old_xy in s
s = s.replace(old_xy, new_xy, 1)

old_sup = 'instantnoodle_supply_on("ldoc11", 2800)'
new_sup = 'instantnoodle_supply_on("ldoc11", 3008)'
assert old_sup in s
s = s.replace(old_sup, new_sup, 1)

open(p, 'w').write(s)
print('Applied S6SY792 16-bit LE coords (8640x19200) and ldoc11 3008mV OK')
EOF

bash /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/build_native_write.sh || true
ls -la --full-time "$R/BUILD/obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837"
grep -n -E "PANEL_W |PANEL_H |ev\[1\] \|" "$R/bsd/dev/instantnoodle_touch.c"
