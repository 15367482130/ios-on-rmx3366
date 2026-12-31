#!/bin/bash
strings -a -n 4 /root/work/payload_exp/kernel > /root/work/kernel.strings
wc -l /root/work/kernel.strings
echo "=== HKMetal / accelerator ==="
grep -nE "HKMetal|HKGPU|MetalPlugin|metal_accel|accelerator" /root/work/kernel.strings | head -40
echo "=== metal boot-arg usage ==="
grep -nE "metal" /root/work/kernel.strings | head -60
echo "=== camtl / backend ==="
grep -nE "camtl|metal_backend|metal_profile|metal_sync" /root/work/kernel.strings | head -20