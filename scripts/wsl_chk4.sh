#!/bin/bash
ls /root/work/sysroot_full/System/Library/Frameworks 2>/dev/null | head -20
ls /root/work/sysroot_full/System/Library/Frameworks/ 2>/dev/null | wc -l
ls -la /root/work/sysroot_full/System/Library/Frameworks/Metal.framework 2>/dev/null
ls /root/work/sysroot_full/redwood 2>/dev/null | head
ls /root/work/sysroot_full/System/Library/PrivateFrameworks 2>/dev/null | wc -l