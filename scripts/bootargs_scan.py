import struct, re, sys

K = r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\k_cur.bin"
d = open(K, "rb").read()
segs = [("__TEXT", 0xfffffff007004000, 0x0, 0x1d0000),
        ("__TEXT_EXEC", 0xfffffff0072c8000, 0x2c4000, 0x964000)]

cmdline = "epoch=1794937359 sb_delay=8 bootcpu=4 cpus=8 cpufreq=1 cs_enforcement_disable=1 board=instantnoodle board_gpu_zap=0x8e21a000 gpu=1 gl=1 ca_fps=90 ca_vbl=1 adsp=1 adsp_mem=0x91b00000 sound=4 sound_amps=1 speaker_reset=0 buttons_volup_vin=1 buttons_voldown_pullup=1 wifi=1 wifi_bdf_native=1 bt=1 bt_ldo=ldoa16 bt_ldo_mv=3024 wifi_rails=smpa6:950,smpa4:1800,smpa5:1900,smpc8:1350 ufs=2 ufs_write=0 hk_data=2 hk_data_mb=1024 var_store=0 var_data=hfs var_data_format=1 modem=5 cell=1 cell_dcm=1 modem_fw_base=616720 modem_quiet=3 modem_chans=139 modem_bringup=1 modem_tftp=1 modem_blk=1024"
names = [t.split("=")[0] for t in cmdline.split()]
print("n tokens", len(names), "chars", len(cmdline))

# gather all adrp+add/ldr effective addresses in one pass, only those inside cstring area page ranges
targets = {}
for nm, v, fo, fs in segs:
    n = fs // 4
    words = struct.unpack_from("<%dI" % n, d, fo)
    for i in range(n):
        w = words[i]
        if (w & 0x9F000000) != 0x90000000:
            continue
        pc = v + i * 4
        immlo = (w >> 29) & 3
        immhi = (w >> 5) & 0x7FFFF
        imm = (immhi << 2) | immlo
        if imm & (1 << 20):
            imm -= 1 << 21
        page = (pc & ~0xfff) + (imm << 12)
        if not (0xfffffff0070b0000 <= page <= 0xfffffff007150000):
            continue
        rd = w & 0x1F
        for j in range(i + 1, min(i + 5, n)):
            w2 = words[j]
            if (w2 & 0xFFC00000) == 0x91000000 or (w2 & 0xFFC00000) == 0xF9400000:
                rn = (w2 >> 5) & 0x1F
                if rn != rd:
                    continue
                imm12 = (w2 >> 10) & 0xFFF
                ea = page + ((imm12 << 3) if (w2 & 0xFFC00000) == 0xF9400000 else imm12)
                targets.setdefault(ea, []).append(v + j * 4)
            break
print("scanned targets", len(targets))
# VA base of kernel: file offset -> va
def off2va(o):
    return 0xfffffff007004000 + o

for nm in names:
    b = nm.encode() + b"\0"
    hits = []
    pos = 0
    while True:
        i = d.find(b, pos)
        if i < 0:
            break
        # only cstring area (offset 0x40000..0x1a0000)? whole file is fine
        hits.append(i)
        pos = i + 1
    refs = []
    for i in hits:
        va = off2va(i)
        if va in targets:
            refs.append((hex(va), [hex(x) for x in targets[va][:3]]))
    print(f"{nm:26s} hits={len(hits):2d} refs={len(refs)} {refs[:3]}")