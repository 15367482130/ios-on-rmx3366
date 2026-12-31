#!/usr/bin/env python3
"""Insert one-shot early UFS diagnostics right after native_write boot-arg parse."""
p = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\upstream\xnu\files\bsd\dev\hk_ufs.c'
s = open(p, 'rb').read().decode('utf-8').replace('\r\n', '\n')

helper = '''static void
hk_say_hex(const char *tag, uint64_t v)
{
	static const char hx[] = "0123456789abcdef";
	char buf[80];
	uint32_t n = 0;

	for (; *tag != 0 && n < sizeof(buf) - 18; tag++) {
		buf[n++] = *tag;
	}
	buf[n++] = ' ';
	for (int i = 60; i >= 0; i -= 4) {
		buf[n++] = hx[(v >> i) & 15];
	}
	buf[n] = 0;
	hk_say(buf);
}

'''
anchor = '''	loader_log_putc('\\n');
}

'''
assert s.count(anchor) == 1
s = s.replace(anchor, anchor + '\n' + helper, 1)

old = '''		hk_say(native_write == 1 ? "ufs: native_write=1 (direct mode ON)" : "ufs: native_write=0");
	}'''
new = '''		hk_say(native_write == 1 ? "ufs: native_write=1 (direct mode ON)" : "ufs: native_write=0");
	}
	/* One-shot early diagnostics: straight into the loader log, before any early return. */
	hk_say("ufs: diag: BEGIN");
	{
		uint64_t diag_pa = 0, diag_hc = 0x1d84000ULL;
		uint32_t have_pa = PE_parse_boot_argn("ufs_shared_pa", &diag_pa, sizeof(diag_pa));

		hk_say_hex("ufs: diag: shared_pa_flag", have_pa);
		hk_say_hex("ufs: diag: shared_pa", diag_pa);
		if (have_pa && diag_pa != 0) {
			vm_offset_t db = ml_io_map_unmappable((vm_offset_t)(diag_pa & ~(UFS_PAGE - 1)),
			    ((diag_pa & (UFS_PAGE - 1)) + sizeof(struct loader_block) + UFS_PAGE - 1) & ~(UFS_PAGE - 1),
			    VM_WIMG_WCOMB);
			volatile struct loader_block *dp = (volatile struct loader_block *)(db + (diag_pa & (UFS_PAGE - 1)));

			hk_say_hex("ufs: diag: magic", (uint64_t)dp->magic);
			hk_say_hex("ufs: diag: parts", dp->parts);
			hk_say_hex("ufs: diag: write_part_plus_one", dp->write_part_plus_one);
			hk_say_hex("ufs: diag: native.hc_pa", dp->native.hc_pa);
		}
		{
			vm_offset_t hc = ml_io_map(diag_hc, 0x3000);

			hk_say_hex("ufs: diag: hc_va", (uint64_t)hc);
			hk_say_hex("ufs: diag: CAP", (uint64_t)*(volatile uint32_t *)(hc + 0x00));
			hk_say_hex("ufs: diag: HCE", (uint64_t)*(volatile uint32_t *)(hc + 0x34));
			hk_say_hex("ufs: diag: HCS", (uint64_t)*(volatile uint32_t *)(hc + 0x30));
			hk_say_hex("ufs: diag: UTRLBA", (uint64_t)*(volatile uint32_t *)(hc + 0x50));
			hk_say_hex("ufs: diag: UTRLBAU", (uint64_t)*(volatile uint32_t *)(hc + 0x54));
			hk_say_hex("ufs: diag: UTRLRSR", (uint64_t)*(volatile uint32_t *)(hc + 0x60));
			hk_say_hex("ufs: diag: UTRLDBR", (uint64_t)*(volatile uint32_t *)(hc + 0x58));
		}
		hk_say("ufs: diag: END");
	}'''
assert s.count(old) == 1
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8'))
print('wrote', p)
