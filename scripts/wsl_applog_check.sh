#!/bin/bash
cd /root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2
grep -rln 'applog' --include=*.c --include=*.h --include=*.cpp bsd osfmk libkern iokit 2>/dev/null | head -10
echo "---- applog hits ----"
grep -rn 'applog' --include=*.c --include=*.h --include=*.cpp bsd osfmk 2>/dev/null | head -20