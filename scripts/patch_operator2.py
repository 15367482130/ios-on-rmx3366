import io
p = '/root/work/instantnoodle-xnu/tools/nf/cell/instantnoodle_cell.c'
s = io.open(p, encoding='utf-8').read()
start = s.index('\t\t\tif ((q[3] | q[4] << 8) == 0x003a && qmi_find(3, &nas_node, &nas_port)')
end = s.index('\t\t\tif ((q[3] | q[4] << 8) == 0x0001) {', start)
s = s[:start] + s[end:]
# remove now-unused nas_node/nas_port declaration (harmless but quiet compile)
old = '''\t\t\tuint32_t nas_node, nas_port;\n'''
if old in s:
    s = s.replace(old, '', 1)
io.open(p, 'w', encoding='utf-8').write(s)
print('removed 0x3a operator block')
