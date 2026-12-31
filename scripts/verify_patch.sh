#!/bin/bash
O=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2/BUILD/obj/DEVELOPMENT_ARM64_BCM2837/bsd/DEVELOPMENT/hk_ufs.o
echo "obj: $(ls -la $O)"
echo "--- kmem_alloc_contig call site ---"
llvm-objdump -d -r "$O" | grep -B 20 "kmem_alloc_contig" | head -80
