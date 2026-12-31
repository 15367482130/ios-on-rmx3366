#!/usr/bin/env python3
"""Add hk_say() (direct loader log ring) diagnostics to hk_ufs.c."""
p = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\upstream\xnu\files\bsd\dev\hk_ufs.c'
s = open(p, 'rb').read().decode('utf-8').replace('\r\n', '\n')

helper = '''/* Direct to the loader's log ring: survives oem stop even when the kernel log wraps. */
static void
hk_say(const char *msg)
{
	extern void loader_log_putc(char c);

	for (; *msg != 0; msg++) {
		loader_log_putc(*msg);
	}
	loader_log_putc('\\n');
}

'''
anchor = 'extern void FlushPoC_DcacheRegion(vm_offset_t va, size_t length);   /* osfmk/arm64/caches_asm.s */\n'
assert s.count(anchor) == 1 and 'hk_say(' not in s
s = s.replace(anchor, anchor + '\n' + helper, 1)


def once(old, new, label):
    global s
    cnt = s.count(old)
    assert cnt == 1, f'{label}: {cnt} matches'
    s = s.replace(old, new, 1)
    print('OK', label)


once('''		ufshc_set_write_enabled(ufs_native_direct_mode);''',
     '''		ufshc_set_write_enabled(ufs_native_direct_mode);
		hk_say(native_write == 1 ? "ufs: native_write=1 (direct mode ON)" : "ufs: native_write=0");''', 'boot arg')

once('''		    ufs_store_name, UFS_DARWIN_FIRST, UFS_DARWIN_BLOCKS);''',
     '''		    ufs_store_name, UFS_DARWIN_FIRST, UFS_DARWIN_BLOCKS);
		hk_say("ufs: native write: synthesized darwin partition (no UEFI handles)");''', 'synthesized')

once('''		if (ufs_native_direct_mode) {
			uint8_t *hdr = kalloc_data(4096, Z_WAITOK), *area;''',
     '''		if (ufs_native_direct_mode) {
			uint8_t *hdr = kalloc_data(4096, Z_WAITOK), *area;

			hk_say("ufs: native direct: entering self-offer path");''', 'enter direct')

once('''			ufshc_set_luns(1u << 0);
			if (hdr == NULL || !ufshc_probe(&offer, false) || ufs_native_in(true) != 0 ||
			    ufshc_read(0, 4096, hdr, 4096) != 0 || memcmp(hdr, "EFI PART", 8) != 0) {
				printf("ufs: native: the direct UFS write path is not usable''',
     '''			ufshc_set_luns(1u << 0);
			hk_say(hdr == NULL ? "ufs: native direct: hdr alloc FAILED" : "ufs: native direct: hdr alloc OK");
			hk_say((offer.area_pa & 0x3ff) == 0 ? "ufs: native direct: area aligned" : "ufs: native direct: area MISALIGNED");
			{
				bool probed = (hdr != NULL) && ufshc_probe(&offer, false);
				int sw = probed ? ufs_native_in(true) : -1;
				int gr = (sw == 0) ? ufshc_read(0, 4096, hdr, 4096) : -1;
				bool gpt = (gr == 0 && memcmp(hdr, "EFI PART", 8) == 0);

				hk_say(probed ? "ufs: native direct: ufshc_probe OK" : "ufs: native direct: ufshc_probe FAILED");
				hk_say(sw == 0 ? "ufs: native direct: switch_in OK" : "ufs: native direct: switch_in FAILED");
				hk_say(gpt ? "ufs: native direct: LUN0 GPT header verified" : "ufs: native direct: GPT read FAILED");
				if (!probed || sw != 0 || !gpt) {
					printf("ufs: native: the direct UFS write path is not usable''', 'direct result')

once('''				ufs_native_on = true;
				printf("ufs: native: LUN 0 GPT header read directly;''',
     '''				ufs_native_on = true;
				hk_say("ufs: native direct: READY for native UFS writes");
				printf("ufs: native: LUN 0 GPT header read directly;''', 'direct ready')

once('''			if (hdr != NULL) {
				kfree_data(hdr, 4096);
			}
			goto native_done;''',
     '''			if (hdr != NULL) {
				kfree_data(hdr, 4096);
			}
			}
			goto native_done;''', 'close direct block')

once('''		if (ufs_write_part >= 0) {
			printf("ufs: /dev/rufs_darwin takes writes,''',
     '''		if (ufs_write_part >= 0) {
			hk_say(ufs_native_direct_mode ? "ufs: /dev/rufs_darwin takes writes (native direct)" :
			    "ufs: /dev/rufs_darwin takes writes (mailbox)");
			printf("ufs: /dev/rufs_darwin takes writes,''', 'write part')

once('''		if (e == 0) {
			ufs_writes++;
			ufs_write_bytes += len;
		} else {
			ufs_write_errors++;
		}''',
     '''		if (e == 0) {
			ufs_writes++;
			ufs_write_bytes += len;
			if (ufs_writes == 1) {
				hk_say("ufs: native direct: FIRST WRITE OK");
			}
		} else {
			ufs_write_errors++;
			if (ufs_write_errors <= 3) {
				hk_say("ufs: native direct: write FAILED");
			}
		}''', 'write result')

open(p, 'wb').write(s.encode('utf-8'))
print('wrote', p)
