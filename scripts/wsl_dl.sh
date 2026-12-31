#!/bin/bash
date
stat -c '%s %n' /root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7.tar.xz 2>/dev/null
pgrep -af "curl|mk-mesa|ninja|meson" | grep -v pgrep | head -5
tail -5 /root/work/mkmesa_run.log 2>/dev/null
tail -3 /root/work/instantnoodle-xnu/xnu-deps/build/mesa/ninja.log 2>/dev/null | cut -c1-200