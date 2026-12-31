import io
p = '/root/work/instantnoodle-xnu/tools/nf/cell/instantnoodle_cell.c'
s = io.open(p, encoding='utf-8').read()
old = '''static int
nas_registration(uint8_t *registration, uint8_t *radio)
{
	uint32_t n;
	const uint8_t *c;
	int e = qmi_call(3, 0x0024, NULL, 0, 3000);

	if (e != 0 || qmi_reply.result != 0 || (c = qmi_tlv(0x01, &n)) == NULL || n < 5) {
		return e != 0 ? e : EIO;
	}
	*registration = c[0];
	*radio = n >= 6 ? c[5] : 0;
'''
new = '''static void
cell_operator_from_plmn(void)
{
	uint32_t n;
	const uint8_t *p = qmi_tlv(0x12, &n);

	if (p == NULL || n < 4 || cell.operator_name[0] != 0) {
		return;
	}
	unsigned mcc = p[0] | p[1] << 8;
	unsigned mnc = p[2] | p[3] << 8;
	const char *name = NULL;

	if (mcc == 460) {
		if (mnc == 0 || mnc == 2 || mnc == 4 || mnc == 7 || mnc == 8) name = "\\xe4\\xb8\\xad\\xe5\\x9b\\xbd\\xe7\\xa7\\xbb\\xe5\\x8a\\xa8"; /* 中国移动 */
		else if (mnc == 1 || mnc == 6 || mnc == 9) name = "\\xe4\\xb8\\xad\\xe5\\x9b\\xbd\\xe8\\x81\\x94\\xe9\\x80\\x9a"; /* 中国联通 */
		else if (mnc == 3 || mnc == 5 || mnc == 11) name = "\\xe4\\xb8\\xad\\xe5\\x9b\\xbd\\xe7\\x94\\xb5\\xe4\\xbf\\xa1"; /* 中国电信 */
		else if (mnc == 15) name = "\\xe4\\xb8\\xad\\xe5\\x9b\\xbd\\xe5\\xb9\\xbf\\xe7\\x94\\xb5"; /* 中国广电 */
	}
	if (name != NULL) {
		strlcpy(cell.operator_name, name, sizeof(cell.operator_name));
		say("modem: operator name from PLMN %03u-%02u: %s\\n", mcc, mnc, cell.operator_name);
	}
}

static int
nas_registration(uint8_t *registration, uint8_t *radio)
{
	uint32_t n;
	const uint8_t *c;
	int e = qmi_call(3, 0x0024, NULL, 0, 3000);

	if (e != 0 || qmi_reply.result != 0 || (c = qmi_tlv(0x01, &n)) == NULL || n < 5) {
		return e != 0 ? e : EIO;
	}
	*registration = c[0];
	*radio = n >= 6 ? c[5] : 0;
	if (*registration == 1) {
		cell_operator_from_plmn();
	}
'''
if old not in s:
    raise SystemExit('pattern not found')
s = s.replace(old, new, 1)
io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
