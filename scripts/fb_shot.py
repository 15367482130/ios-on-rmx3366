import sys, os
sys.path.insert(0, r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1")
import fb_libusb
out = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\shot.raw"
fb = fb_libusb.open_fastboot()
print("screen:", fb.cmd("getvar screen"))
print("shot:", fb.cmd("oem screenshot"))
fb.read_stream("upload", out)
print("done")
