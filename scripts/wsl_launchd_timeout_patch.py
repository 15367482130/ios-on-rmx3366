#!/usr/bin/env python3
# Patch the launchd actually exec'd on this boot (/sbin/launchd.darwin, per
# /etc/rc "exec /sbin/launchd.darwin") AND its twin launchd.ios:
# the per-service "launch timeout" watchdog timer is armed from service field
# #820 (seconds, default 5) at 0x10001b510 (ldr w8,[x19,#820]); force it to 45 s
# so extensions like WallpaperKit CollectionsPoster get enough time to finish
# Metal shader compilation and first-frame decode before being killed.
import struct, sys

OFF_LDR = 0x1b510          # file offset == vma - 0x100000000
EXPECT = 0xB9433668        # ldr w8, [x19, #820]
NEW = 0x528005A8           # movz w8, #45

for P in ("/root/work/sysroot_full/sbin/launchd.darwin",
          "/root/work/sysroot_full/sbin/launchd.ios"):
    data = bytearray(open(P, "rb").read())
    cur = struct.unpack_from("<I", data, OFF_LDR)[0]
    print(P, "at 0x%x: 0x%08x" % (OFF_LDR, cur))
    if cur == NEW:
        print("  already patched")
    elif cur == EXPECT:
        struct.pack_into("<I", data, OFF_LDR, NEW)
        open(P, "wb").write(data)
        print("  patched -> 0x%08x" % NEW)
    else:
        print("  UNEXPECTED instruction, aborting")
        sys.exit(1)
