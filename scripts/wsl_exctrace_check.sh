#!/bin/bash
F=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2/osfmk/arm64/user_exception_trace.c
sed -n '135,235p' "$F"