p = '/root/work/instantnoodle-xnu/tools/nf/cell/instantnoodle_cell.c'
s = open(p).read()
old = '''\t\tk = 2;
\t\tcell_arg("modem_data6", &k, sizeof(k));
\t\toption_data6 = k;
'''
new = '''\t\tk = 0;
\t\tcell_arg("modem_data6", &k, sizeof(k));
\t\toption_data6 = k;
'''
if old not in s:
    raise SystemExit('anchor not found')
s = s.replace(old, new, 1)
open(p, 'w').write(s)
print('default modem_data6 -> 0')
