import uuid, struct
from dis_ufs import data, dis

for a in range(0x191a0, 0x19230, 16):
    u = uuid.UUID(bytes_le=data[a:a+16])
    print(f'GUID @{a:#x}: {u}')

print('raw bytes 0x149e0..0x14a80:')
print(data[0x149e0:0x14a80])

print('=== dis 0x2e00..0x2f00 ===')
print(dis(0x2e00, 0x2f00))
