import io
p = '/root/work/instantnoodle-xnu/tools/nf/cell/instantnoodle_cell.c'
s = io.open(p, encoding='utf-8').read()
a = s.index('static void\ncell_operator_from_plmn(void)')
b = s.index('\nstatic int\nnas_registration', a)
new = '''static void
cell_operator_from_plmn(void)
{
	uint32_t n;
	const uint8_t *p = qmi_tlv(0x12, &n);

	if (p == NULL || n < 4) {
		say("modem: op: no PLMN TLV (p=%d n=%u)\\n", p != NULL, n);
		return;
	}
	unsigned mcc = p[0] | p[1] << 8;
	unsigned mnc = p[2] | p[3] << 8;
	say("modem: op: PLMN %03u-%02u, current name first byte %u\\n", mcc, mnc, (unsigned char)cell.operator_name[0]);
	if (cell.operator_name[0] != 0) {
		return;
	}
	const char *name = NULL;

	if (mcc == 460) {
		if (mnc == 0 || mnc == 2 || mnc == 4 || mnc == 7 || mnc == 8) name = "China Mobile";
		else if (mnc == 1 || mnc == 6 || mnc == 9) name = "China Unicom";
		else if (mnc == 3 || mnc == 5 || mnc == 11) name = "China Telecom";
		else if (mnc == 15) name = "China Broadnet";
	}
	if (name != NULL) {
		strlcpy(cell.operator_name, name, sizeof(cell.operator_name));
		say("modem: op: set operator name to %s\\n", cell.operator_name);
	}
}
'''
s = s[:a] + new + s[b:]
io.open(p, 'w', encoding='utf-8').write(s)
print('ascii debug patched')
