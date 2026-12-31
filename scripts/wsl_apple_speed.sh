#!/bin/bash
U='https://updates.cdn-apple.com/2023SpringFCS/fullrestores/032-85130/6AB0D10A-8AF9-4F6C-8CF5-A1B315CABE88/iPhone10,3,iPhone10,6_16.5_20F66_Restore.ipsw'
timeout 25 curl -sL -r 0-3000000 -o /dev/null --max-time 20 -w "apple cdn: http=%{http_code} size=%{size_download} speed=%{speed_download} B/s\n" "$U" || echo "apple cdn: fail/timeout"
which 7z 7za 7zr p7zip 2>/dev/null || echo "no 7z"