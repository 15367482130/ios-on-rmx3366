#!/bin/bash
ls -la /root/work/ 2>/dev/null | head -40
echo ====
find /root /mnt/c/Users/79908/WorkBuddy -maxdepth 4 \( -name '*.dmg' -o -name '*.ipsw' -o -iname '*dyld_shared_cache*' -o -name 'ipsw' \) 2>/dev/null | head -20
echo ==== tools
which ipsw 2>/dev/null; ls /root/work/instantnoodle-xnu/xnu-deps/host/bin 2>/dev/null | head -30