#!/bin/bash
set -e
W=/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work
mkdir -p /root/theos/sdks /root/theos/toolchain
tar -xJf "$W/iPhoneOS16.5.sdk.tar.xz" -C /root/theos/sdks
tar -xJf "$W/iOSToolchain-x86_64.tar.xz" -C /root/theos/toolchain
echo '--- sdk ---'
ls -d /root/theos/sdks/*
echo '--- toolchain ---'
ls /root/theos/toolchain/linux/iphone/bin/ | head -20
echo '--- clang ---'
/root/theos/toolchain/linux/iphone/bin/clang --version | head -2
