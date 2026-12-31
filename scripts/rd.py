d = open(r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\loader_logfix.efi", "rb").read()


def rd(va, n=64):
    if 0xa1001000 <= va < 0xa1001000 + 0xb200:
        off = 0x400 + (va - 0xa1001000)
    elif 0xa100d000 <= va < 0xa100d000 + 0x3e00:
        off = 0xb600 + (va - 0xa100d000)
    elif 0xa1011000 <= va < 0xa1011000 + 0x4200:
        off = 0xf400 + (va - 0xa1011000)
    else:
        return b"??"
    return d[off:off + n]


vas = [0xa100ded4, 0xa100ec08, 0xa100df7c, 0xa100efc0, 0xa100ee90, 0xa100df14, 0xa100e368, 0xa100dfd4, 0xa100ded0]
for va in vas:
    b = rd(va)
    print(hex(va), repr(b[:36].split(b"\0")[0]))
print("---- rdata 0xed0..0x1000 dump ----")
import struct
base = 0xa100d000
r = d[0xb600:0xb600 + 0x3e00]
for va in [0xa100df7c, 0xa100eff0, 0xa100ded0]:
    pass
# print printable strings with addresses in rdata around 0xe00-0x1100
import re
for m in re.finditer(rb"[ -~]{2,}", r):
    va = base + m.start()
    if 0xa100de80 <= va <= 0xa100e100:
        print(hex(va), repr(m.group().decode("latin1")))