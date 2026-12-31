import time, sys
import usb.core
t0 = time.time()
seen = []
end = t0 + 75
while time.time() < end:
    try:
        devs = list(usb.core.find(find_all=True, idVendor=0x18D1))
    except Exception as e:
        devs = []
        print("err", e)
    cur = []
    for d in devs:
        cur.append(f"{d.idProduct:04x}@{d.bus}/{d.address}")
    line = " ".join(cur) if cur else "-"
    if not seen or seen[-1][1] != line:
        print(f"{time.time()-t0:6.2f}s  {line}", flush=True)
    seen.append((time.time(), line))
    time.sleep(0.5)
