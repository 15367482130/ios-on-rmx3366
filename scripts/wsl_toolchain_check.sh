#!/bin/bash
echo "--- theos ---"
ls /root/theos
ls /root/theos/sdks
ls /root/theos/toolchain 2>/dev/null
ls /root/theos/toolchain/linux/iphone/bin 2>/dev/null | head -30
echo "--- sdk ---"
S=/root/theos/sdks/iPhoneOS16.5.sdk
ls $S | head
ls $S/System/Library/Frameworks | grep -iE "Metal|Foundation|IOKit|UIKit|QuartzCore" 
ls $S/System/Library/Frameworks/Metal.framework 2>/dev/null | head
ls $S/usr/lib | grep -iE "objc|System|tbd" | head -10
echo "--- pip/meson ---"
python3 -m pip --version 2>&1 | head -2
command -v meson; command -v ninja
apt-cache policy python3-venv 2>/dev/null | head -3
echo "--- disk ---"
df -h /root | tail -1