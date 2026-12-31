import re

raw = open('baseline/loader_payload_raw.bin', 'rb').read()
print('=== loader strings 0x30b800..0x30e900 ===')
for m in re.finditer(rb'[\x20-\x7e]{5,}', raw[0x30b800:0x30e900]):
    print(f'{0x30b800+m.start():08x}: {m.group().decode()}')

itn = open('baseline/ios-on-rmx3366-exp-v1/itn-exp.bin', 'rb').read()
print('\n=== kernel hk_ufs strings 0xb8290..0xb8e50 ===')
for m in re.finditer(rb'[\x20-\x7e]{4,}', itn[0xb8290:0xb8e50]):
    print(f'{0xb8290+m.start():08x}: {m.group().decode()}')
