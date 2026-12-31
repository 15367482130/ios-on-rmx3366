p = "/tmp/cellbuild.py"
s = open(p).read()
old = '''repodev=K/"xnu/files/bsd/dev"; stdev=stage/"xnu/files/bsd/dev"; stdev.mkdir(parents=True,exist_ok=True)
for p in repodev.glob("*.c"):
    if not (stdev/p.name).exists(): shutil.copyfile(p, stdev/p.name)'''
new = '''repodev=K/"xnu/files/bsd/dev"; stdev=stage/"xnu/files/bsd/dev"; stdev.mkdir(parents=True,exist_ok=True)
for p in list(repodev.glob("*.c"))+list(repodev.glob("*.h")):
    shutil.copyfile(p, stdev/p.name)'''
assert old in s
s = s.replace(old, new)
old2 = '''NEW=["instantnoodle_cell","hk_mhi","cell_net","cell_dt","hk_tz","hk_keywrap"]'''
new2 = '''NEW=["instantnoodle_cell","hk_mhi","cell_net","cell_dt","hk_tz","hk_keywrap","hk_ufs","hk_ufshc"]'''
assert old2 in s
s = s.replace(old2, new2)
old3 = '''UNITS=["hk_qrtr_core","hk_qrtr_mhi","hk_abp_nas","hk_abp_nas_worker","hk_qmi_radio","modem_mhi","modem_sahara","modem_fat","hk_qmi_loc","instantnoodle_modem","hk_qmux_frontend","HKCellularQMUX","hk_qmi","hk_wifi","kern_minimac","subr_log_stream","hk_adsp","hk_sound","hk_mic","hk_speaker","instantnoodle_speaker","MiniAppleKeyStore"]'''
new3 = '''UNITS=["hk_qrtr_core","hk_qrtr_mhi","hk_abp_nas","hk_abp_nas_worker","hk_qmi_radio","modem_mhi","modem_sahara","modem_fat","hk_qmi_loc","instantnoodle_modem","hk_qmux_frontend","HKCellularQMUX","hk_qmi","hk_wifi","kern_minimac","subr_log_stream","hk_adsp","hk_sound","hk_mic","hk_speaker","instantnoodle_speaker","MiniAppleKeyStore"]'''
# already same; just add include path
old4 = '''cc[1:1]=["-I",str(fs),"-I",str(XNU/"bsd/dev")]'''
new4 = '''cc[1:1]=["-I",str(fs),"-I",str(stage/"xnu/files/bsd/dev"),"-I",str(XNU/"bsd/dev")]'''
assert old4 in s
s = s.replace(old4, new4)
# for hk_ufs/hk_ufshc, where should be stage dev (NEW forces tools/nf/cell); fix mapping
old5 = '''where=stage/"tools/nf/cell" if name in NEW else stage/"tools/nf/modem" if name in ("modem_mhi","modem_sahara","modem_fat","instantnoodle_modem") else fs/"kern" if name in ("kern_minimac","subr_log_stream") else fs/"dev"'''
new5 = '''where=stage/"tools/nf/cell" if name in NEW and name not in ("hk_ufs","hk_ufshc") else fs/"dev" if name in ("hk_ufs","hk_ufshc") else stage/"tools/nf/modem" if name in ("modem_mhi","modem_sahara","modem_fat","instantnoodle_modem") else fs/"kern" if name in ("kern_minimac","subr_log_stream") else fs/"dev"'''
assert old5 in s
s = s.replace(old5, new5)
open(p, "w").write(s)
print("ok")
