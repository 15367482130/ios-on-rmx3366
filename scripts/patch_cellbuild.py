p = "/tmp/cellbuild.py"
s = open(p).read()
old = '''UNITS=["hk_qrtr_core","hk_qrtr_mhi","hk_abp_nas","hk_abp_nas_worker","hk_qmi_radio","modem_mhi","instantnoodle_modem","hk_qmux_frontend","HKCellularQMUX","hk_qmi","hk_wifi","kern_minimac","subr_log_stream","hk_adsp","hk_sound","hk_mic","hk_speaker","instantnoodle_speaker","MiniAppleKeyStore"]
NEW=["instantnoodle_cell","hk_mhi","cell_net","cell_dt","hk_tz","hk_keywrap"]'''
new = '''UNITS=["hk_qrtr_core","hk_qrtr_mhi","hk_abp_nas","hk_abp_nas_worker","hk_qmi_radio","modem_mhi","modem_sahara","modem_fat","hk_qmi_loc","gnss_fix_observe","radio_observe","instantnoodle_modem","hk_qmux_frontend","HKCellularQMUX","hk_qmi","hk_wifi","kern_minimac","subr_log_stream","hk_adsp","hk_sound","hk_mic","hk_speaker","instantnoodle_speaker","MiniAppleKeyStore"]
NEW=["instantnoodle_cell","hk_mhi","cell_net","cell_dt","hk_tz","hk_keywrap"]'''
assert old in s
s = s.replace(old, new)
old2 = '''srcm=K/"tools/nf/modem"; dstm=stage/"tools/nf/modem"; dstm.mkdir(parents=True,exist_ok=True)
for p in srcm.glob("*.inc"):
    if not (dstm/p.name).exists(): shutil.copyfile(p, dstm/p.name)'''
new2 = '''srcm=K/"tools/nf/modem"; dstm=stage/"tools/nf/modem"; dstm.mkdir(parents=True,exist_ok=True)
for p in list(srcm.glob("*.inc"))+list(srcm.glob("*.h"))+list(srcm.glob("*.c")):
    if not (dstm/p.name).exists(): shutil.copyfile(p, dstm/p.name)
repodev=K/"xnu/files/bsd/dev"; stdev=stage/"xnu/files/bsd/dev"; stdev.mkdir(parents=True,exist_ok=True)
for p in repodev.glob("*.c"):
    if not (stdev/p.name).exists(): shutil.copyfile(p, stdev/p.name)
reposys=K/"xnu/files/bsd/sys"; stsys=stage/"xnu/files/bsd/sys"; stsys.mkdir(parents=True,exist_ok=True)
for p in reposys.glob("*.h"):
    if not (stsys/p.name).exists(): shutil.copyfile(p, stsys/p.name)'''
assert old2 in s
s = s.replace(old2, new2)
old3 = '''where=stage/"tools/nf/cell" if name in NEW else stage/"tools/nf/modem" if name in ("modem_mhi","instantnoodle_modem") else fs/"kern" if name in ("kern_minimac","subr_log_stream") else fs/"dev"'''
new3 = '''where=stage/"tools/nf/cell" if name in NEW else stage/"tools/nf/modem" if name in ("modem_mhi","modem_sahara","modem_fat","gnss_fix_observe","radio_observe","instantnoodle_modem") else fs/"kern" if name in ("kern_minimac","subr_log_stream") else fs/"dev"'''
assert old3 in s
s = s.replace(old3, new3)
open(p, "w").write(s)
print("ok")
