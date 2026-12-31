#!/bin/bash
# inspect strings of existing injected dylibs
cd /root/work/rd_extract/lib
for f in libhakios.dylib libhakios.gl.dylib libhakios.sb.dylib libhakios.app.dylib libhakios.media.dylib libhackios-bt.dylib libhakios.tweaks.dylib; do
  echo "==== $f"
  strings -a -n 6 "$f" | grep -E "redwood|hackios|HKMetal|OSMesa|gl\.dylib|metal|Metal" | sort -u | head -40
done
echo "==== bin/init paths"
strings -a -n 6 /root/work/rd_extract/sbin/init | grep -E "redwood|hackios|inject|exec_inject" | sort -u | head -60