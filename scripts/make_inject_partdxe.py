s = open('inject_ufsdxe4.py').read()
s = s.replace("UFS = os.path.join(BASE, 'work', 'dl_alioth_QcomPkg_Drivers_UFSDxe_UFSDxe.efi')",
              "UFS = os.path.join(BASE, 'work', 'hkos_part_dxe.efi')")
s = s.replace("OUT_IMG = os.path.join(BASE, 'work', 'loader-ufs4.img')",
              "OUT_IMG = os.path.join(BASE, 'work', 'loader-partdxe.img')")
s = s.replace("OUT_RAW = os.path.join(BASE, 'work', 'raw-ufs4.bin')",
              "OUT_RAW = os.path.join(BASE, 'work', 'raw-partdxe.bin')")
s = s.replace("DEPEX_BYTES = bytes.fromhex('02D0C7E5F439D2CB47AACD7F66EF763238026B305FFA7DF4C4A4A47D882F8204EC300308')",
              "DEPEX_BYTES = bytes.fromhex('02215B4E965964D2118E3900A0C969723B0308')  # PUSH gEfiBlockIo; END")
s = s.replace("'UFSDxe'.encode('utf-16le')", "'HKOSPartDxe'.encode('utf-16le')")
s = s.replace("'0D35CD8E-97EA-4F9A-96AF-0F0D89F76567'", "'D5F2B7A1-3C4E-4F80-9B12-6E8F0A1C2D33'")
open('inject_partdxe.py', 'w').write(s)
print('written inject_partdxe.py')
