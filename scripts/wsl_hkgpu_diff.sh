#!/bin/bash
# Compare HKGPU log strings in the phone's kernel (Nov 19 build) with the Dec 29 source.
grep -oE 'HKGPU: [^"]*' /root/work/instantnoodle-xnu/xnu/files/iokit/Kernel/HKGPU.cpp | sed 's/\\n$//' | sort -u > /tmp/src_hkgpu.txt
grep 'HKGPU:' /root/work/kernel.strings | sed 's/^[0-9]*://' | sort -u > /tmp/bin_hkgpu.txt
echo "src strings: $(wc -l < /tmp/src_hkgpu.txt)  kernel strings: $(wc -l < /tmp/bin_hkgpu.txt)"
echo "=== in source but not in kernel binary ==="
comm -23 /tmp/src_hkgpu.txt /tmp/bin_hkgpu.txt | head -40
echo "=== in kernel binary but not in source ==="
comm -13 /tmp/src_hkgpu.txt /tmp/bin_hkgpu.txt | head -40