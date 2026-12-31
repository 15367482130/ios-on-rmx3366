import re, zlib, struct, lzma

raw = open('baseline/loader_payload_raw.bin', 'rb').read()
inner_off = raw.find(b'UFSDxe')
print('raw len', hex(len(raw)))

# Search raw (decompressed UEFI) for loader strings
def find_strs(buf, label, keywords):
    print(f'=== {label} ({len(buf)} bytes) ===')
    for kw in keywords:
        k = kw.encode()
        pos = [m.start() for m in re.finditer(re.escape(k), buf)]
        print(f'  {kw}: {len(pos)} hits', [hex(p) for p in pos[:8]])

kw = ['ufs_shared_pa', 'rufs_darwin', 'ufs_darwin', 'darwin_lba', 'darwin_blocks', 'ufs_write', 'var_store',
      'block_bios', 'ufs=2', 'EFI_PARTITION_INFO_PROTOCOL', 'block service', 'no partition information',
      'takes writes', 'ufs_name', 'hk_ufs', 'rufs_', 'ufs=', 'BLOCK_VERSION', 'lba']

find_strs(raw, 'UEFI raw (loader raw)', kw)

# Also inner loader.efi inside XNUP or inner LZMA FV? XNUP is loader itself or xnu loader payload?
itn = open('baseline/ios-on-rmx3366-exp-v1/itn-exp.bin', 'rb').read()
find_strs(itn, 'itn-exp.bin', kw + ['var_save', 'kern.hackios.var_save', 'root_apfs', 'ufs_lun'])
