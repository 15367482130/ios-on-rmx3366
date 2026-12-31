#!/bin/bash
ls -la /root/work/sysroot_full/sbin/
for f in /root/work/sysroot_full/sbin/launchd*; do
  echo "== $f"
  file "$f" 2>/dev/null | head -1
  strings -a "$f" | grep -i -E 'hanging|check-in|checkin' | head -8
done