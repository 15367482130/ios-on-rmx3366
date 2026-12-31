#!/bin/bash
set -e
R=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2

# 1) touch supply patch (backup once)
if [ ! -f "$R/bsd/dev/instantnoodle_touch.c.bak" ]; then
    cp "$R/bsd/dev/instantnoodle_touch.c" "$R/bsd/dev/instantnoodle_touch.c.bak"
fi
python3 - << 'EOF'
import os
R = '/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2'
p = R + '/bsd/dev/instantnoodle_touch.c'
s = open(p).read()
old = 'instantnoodle_supply_on("ldoa13", 3008)'
new = 'instantnoodle_supply_on("ldoc11", 2800)'
if new not in s:
    assert old in s, 'supply pattern missing'
    s = s.replace(old, new, 1)
    open(p, 'w').write(s)
print('touch supply patch present:', new in open(p).read())

p2 = R + '/bsd/dev/hk_input.c'
if not os.path.exists(p2 + '.bak'):
    open(p2 + '.bak', 'w').write(open(p2).read())
s2 = open(p2).read()
anchor = '''	if (major < 0 || devfs_make_node(makedev(major, 0), DEVFS_CHAR, UID_ROOT, GID_WHEEL, 0666, "hk-touch") == NULL) {
		printf("hk-touch: cannot create the device\\n");
	}'''
add = anchor + '''
	if (major >= 0) {
		(void)devfs_make_node(makedev(major, 0), DEVFS_CHAR, UID_ROOT, GID_WHEEL, 0666, "hakios-touch");
	}'''
if '"hakios-touch"' not in s2:
    assert anchor in s2, 'hk_input anchor missing'
    s2 = s2.replace(anchor, add, 1)
    open(p2, 'w').write(s2)
print('hakios-touch alias present:', '"hakios-touch"' in open(p2).read())
EOF

# 2) build kernel (includes hk_ufs.c HKD 64-slot scanner via build_native_write.sh)
bash /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/build_native_write.sh || true
ls -la --full-time "$R/BUILD/obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837"
strings "$R/BUILD/obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837" | grep -c "hakios-touch"
