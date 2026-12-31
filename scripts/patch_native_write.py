#!/usr/bin/env python3
"""Add native UFS write support to hk_ufshc.c/h and hk_ufs.c (ufs_native_write=1)."""
import os

DEV = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\upstream\xnu\files\bsd\dev'


def patch(path, subs):
    p = os.path.join(DEV, path)
    s = open(p, 'rb').read().decode('utf-8')
    s = s.replace('\r\n', '\n')
    for old, new, label in subs:
        cnt = s.count(old)
        assert cnt == 1, f'{path}: {label}: expected 1 match, got {cnt}'
        s = s.replace(old, new, 1)
        print(f'  OK {path}: {label}')
    open(p, 'wb').write(s.encode('utf-8'))


# ---------- hk_ufshc.h ----------
patch('hk_ufshc.h', [
    ('int ufshc_read(uint8_t lun, uint64_t offset, uint8_t *dst, uint64_t len);',
     'int ufshc_read(uint8_t lun, uint64_t offset, uint8_t *dst, uint64_t len);\n'
     'void ufshc_set_write_enabled(bool on);\n'
     'int ufshc_write(uint8_t lun, uint64_t offset, const uint8_t *src, uint64_t len);',
     'write declarations'),
])

# ---------- hk_ufshc.c ----------
patch('hk_ufshc.c', [
    ('static uint32_t hc_lun_mask = 1;                /* the logical units reads may go to: LUN 0 */',
     'static uint32_t hc_lun_mask = 1;                /* the logical units reads may go to: LUN 0 */\n'
     'static bool hc_write_enabled;                   /* ufs_native_write=1: WRITE(10/16) allowed */',
     'hc_write_enabled global'),

    ('''	const uint8_t *cdb = upiu + 16;
	uint32_t dd = dw0 & UTRD_DD_MASK;
	uint64_t expected = (uint64_t)upiu[12] << 24 | (uint64_t)upiu[13] << 16 | (uint64_t)upiu[14] << 8 | upiu[15];
	uint8_t lun = upiu[2];

	/* the data direction: from the device, or none -- never to it */
	if (dd == UTRD_DD_OUT || dd == UTRD_DD_MASK) {
		return "data from host to device";
	}
	if (!any_command_type && (dw0 & UTRD_CT_MASK) != UTRD_CT_UFS) {
		return "not a UFS storage command type";
	}
	/* a SCSI command, and its flags: never W */
	if ((upiu[0] & 0x3f) != UPIU_COMMAND) {
		return "not a SCSI command (a query, task management, NOP, ...)";
	}
	if (upiu[1] & UPIU_FLAG_WRITE) {
		return "the W flag";
	}
	if (upiu[4] & 0x0f) {
		return "not the SCSI command set";
	}
	/* a normal logical unit, and one reads may go to now */
	if (lun & LUN_WELL_KNOWN) {
		return "a well-known logical unit";
	}
	if (lun >= 8 || (lun_mask & (1u << lun)) == 0) {
		return "a logical unit reads do not go to now";
	}
	/* the operation */
	switch (cdb[0]) {
	case 0x28:      /* READ(10) */
	case 0x88: {    /* READ(16) */
		uint64_t blocks = cdb[0] == 0x28 ? ((uint64_t)cdb[7] << 8 | cdb[8]) :
		    ((uint64_t)cdb[10] << 24 | (uint64_t)cdb[11] << 16 | (uint64_t)cdb[12] << 8 | cdb[13]);

		if (dd != UTRD_DD_IN || (upiu[1] & UPIU_FLAG_READ) == 0) {
			return "a read without data from the device";
		}
		if (blocks == 0 || expected != blocks * BLOCK) {
			return "a read whose length is not what the UPIU expects";
		}
		return NULL;
	}''',
     '''	const uint8_t *cdb = upiu + 16;
	uint32_t dd = dw0 & UTRD_DD_MASK;
	uint64_t expected = (uint64_t)upiu[12] << 24 | (uint64_t)upiu[13] << 16 | (uint64_t)upiu[14] << 8 | upiu[15];
	uint8_t lun = upiu[2];
	bool write = hc_write_enabled && dd == UTRD_DD_OUT && upiu[1] == UPIU_FLAG_WRITE;

	/* the data direction: from the device, to it only when writing is enabled, or none -- never 3 */
	if (dd == UTRD_DD_MASK || (dd == UTRD_DD_OUT && !write)) {
		return "data from host to device";
	}
	if (!any_command_type && (dw0 & UTRD_CT_MASK) != UTRD_CT_UFS) {
		return "not a UFS storage command type";
	}
	/* a SCSI command, and its flags: W only on a write-enabled command, never both R and W */
	if ((upiu[0] & 0x3f) != UPIU_COMMAND) {
		return "not a SCSI command (a query, task management, NOP, ...)";
	}
	if ((upiu[1] & UPIU_FLAG_WRITE) && !write) {
		return "the W flag";
	}
	if (upiu[1] & UPIU_FLAG_READ) {
		if (dd != UTRD_DD_IN) {
			return "reading with data in the wrong direction";
		}
	} else if (!write && dd != UTRD_DD_NONE) {
		return "data without a read or write flag";
	}
	if (upiu[4] & 0x0f) {
		return "not the SCSI command set";
	}
	/* a normal logical unit, and one reads/writes may go to now */
	if (lun & LUN_WELL_KNOWN) {
		return "a well-known logical unit";
	}
	if (lun >= 8 || (lun_mask & (1u << lun)) == 0) {
		return "a logical unit this driver does not use now";
	}
	/* the operation */
	switch (cdb[0]) {
	case 0x28:      /* READ(10) */
	case 0x88: {    /* READ(16) */
		uint64_t blocks = cdb[0] == 0x28 ? ((uint64_t)cdb[7] << 8 | cdb[8]) :
		    ((uint64_t)cdb[10] << 24 | (uint64_t)cdb[11] << 16 | (uint64_t)cdb[12] << 8 | cdb[13]);

		if (dd != UTRD_DD_IN || (upiu[1] & UPIU_FLAG_READ) == 0) {
			return "a read without data from the device";
		}
		if (blocks == 0 || expected != blocks * BLOCK) {
			return "a read whose length is not what the UPIU expects";
		}
		return NULL;
	}
	case 0x2a:      /* WRITE(10) */
	case 0x8a: {    /* WRITE(16) */
		uint64_t blocks = cdb[0] == 0x2a ? ((uint64_t)cdb[7] << 8 | cdb[8]) :
		    ((uint64_t)cdb[10] << 24 | (uint64_t)cdb[11] << 16 | (uint64_t)cdb[12] << 8 | cdb[13]);

		if (!write) {
			return "a write while writing is not enabled";
		}
		if (blocks == 0 || expected != blocks * BLOCK) {
			return "a write whose length is not what the UPIU expects";
		}
		return NULL;
	}''',
     'hc_refusal write whitelist'),

    ('''		{ UPIU_COMMAND, UPIU_FLAG_WRITE, 0, 0x2a, 0, 1, 4096, UTRD_DD_OUT, false, "WRITE(10)" },
		{ UPIU_COMMAND, UPIU_FLAG_WRITE, 0, 0x8a, 0, 1, 4096, UTRD_DD_OUT, false, "WRITE(16)" },''',
     '''		{ UPIU_COMMAND, UPIU_FLAG_WRITE, 0, 0x2a, 0, 1, 4096, UTRD_DD_OUT, hc_write_enabled, "WRITE(10)" },
		{ UPIU_COMMAND, UPIU_FLAG_WRITE, 0, 0x8a, 0, 1, 4096, UTRD_DD_OUT, hc_write_enabled, "WRITE(16)" },''',
     'selftest write cases'),

    ('''		hc_make_tur(&c, 0, 0);
		right &= hc_refusal(c.upiu, c.dw0, 1u << 0, false) == NULL;
	}
	hc_say("ufs: native: whitelist tried on %u commands made up and never sent -- READ(10/16), TEST UNIT READY, READ "
	    "CAPACITY of LUN 0 pass; WRITE(10/16), UNMAP, a READ with data host to device, a READ with the W flag, the "
	    "RPMB/BOOT/device/REPORT LUNS units, LUN 3, FORMAT, START STOP, SYNCHRONIZE CACHE, WRITE BUFFER, SECURITY "
	    "PROTOCOL, MODE SELECT, query, task management, NOP refused: %s\\n",''',
     '''		hc_make_tur(&c, 0, 0);
		right &= hc_refusal(c.upiu, c.dw0, 1u << 0, false) == NULL;
		hc_make_write(&c, 0, 1, 12345, 64);
		right &= (hc_refusal(c.upiu, c.dw0, 1u << 0, false) == NULL) == hc_write_enabled;
		hc_make_write(&c, 2, 1, 12345, 64);
		right &= hc_refusal(c.upiu, c.dw0, 1u << 0, false) != NULL;
	}
	hc_say("ufs: native: whitelist tried on %u commands made up and never sent -- READ(10/16), TEST UNIT READY, READ "
	    "CAPACITY of LUN 0%s pass; UNMAP, a READ with data host to device, a READ with the W flag, the "
	    "RPMB/BOOT/device/REPORT LUNS units, LUN 3, FORMAT, START STOP, SYNCHRONIZE CACHE, WRITE BUFFER, SECURITY "
	    "PROTOCOL, MODE SELECT, query, task management, NOP refused: %s\\n",''',
     'selftest make_write checks'),

    ('''	    (unsigned)(sizeof(cases) / sizeof(cases[0])) + 3, right ? "as it should" : "WRONG");''',
     '''	    (unsigned)(sizeof(cases) / sizeof(cases[0])) + 5,
	    hc_write_enabled ? ", and WRITE(10/16) of LUN 0" : "",
	    right ? "as it should" : "WRONG");''',
     'selftest format string args'),

    ('''static void
hc_make_tur(struct hc_cmd *c, uint8_t lun, uint8_t tag)''',
     '''static void
hc_make_write(struct hc_cmd *c, uint8_t lun, uint8_t tag, uint32_t lba, uint32_t blocks)
{
	uint32_t bytes = blocks * BLOCK;

	bzero(c, sizeof(*c));
	c->upiu[0] = UPIU_COMMAND;
	c->upiu[1] = UPIU_FLAG_WRITE;           /* simple task attribute, with the W flag */
	c->upiu[2] = lun;
	c->upiu[3] = tag;
	c->upiu[12] = (uint8_t)(bytes >> 24);
	c->upiu[13] = (uint8_t)(bytes >> 16);
	c->upiu[14] = (uint8_t)(bytes >> 8);
	c->upiu[15] = (uint8_t)bytes;
	c->upiu[16] = 0x2a;                     /* WRITE(10) */
	c->upiu[18] = (uint8_t)(lba >> 24);
	c->upiu[19] = (uint8_t)(lba >> 16);
	c->upiu[20] = (uint8_t)(lba >> 8);
	c->upiu[21] = (uint8_t)lba;
	c->upiu[23] = (uint8_t)(blocks >> 8);
	c->upiu[24] = (uint8_t)blocks;
	c->dw0 = UTRD_CT_UFS | UTRD_DD_OUT;     /* host to device, no interrupt, no inline encryption */
}

static void
hc_make_tur(struct hc_cmd *c, uint8_t lun, uint8_t tag)''',
     'hc_make_write'),

    ('''/* ---- the proof, and the switches ---- */''',
     '''/* ---- writing ---- */

void
ufshc_set_write_enabled(bool on)
{
	hc_write_enabled = on;
}

int
ufshc_write(uint8_t lun, uint64_t offset, const uint8_t *src, uint64_t len)
{
	struct {
		struct hc_slot *slot;
		uint32_t lba, blocks, skip, take;
	} q[SLOTS];
	uint32_t head = 0, tail = 0, per = hc_slot_buffer / BLOCK;
	int error = 0;

	if (!hc_write_enabled || !hc_usable || !hc_in || hc_dead || hc_closed) {
		return ENXIO;
	}
	while ((len > 0 && error == 0) || head != tail) {
		while (len > 0 && error == 0 && tail - head < SLOTS) {
			uint64_t first = offset / BLOCK, skip = offset % BLOCK;
			uint64_t blocks = (skip + len + BLOCK - 1) / BLOCK, take;
			struct hc_slot *s = hc_take(head == tail);
			struct hc_cmd c;
			int e;

			if (s == NULL) {
				if (head == tail) {
					error = ENXIO;
				}
				break;
			}
			if (blocks > per) {
				blocks = per;
			}
			if (first + blocks > 0xffffffffULL) {
				hc_give(s);
				error = EINVAL;
				break;
			}
			take = blocks * BLOCK - skip;
			if (take > len) {
				take = len;
			}
			hc_make_write(&c, lun, (uint8_t)s->number, (uint32_t)first, (uint32_t)blocks);
			FlushPoC_DcacheRegion((vm_offset_t)s->data, (size_t)blocks * BLOCK);
			memcpy(s->data + skip, src, (size_t)take);
			FlushPoC_DcacheRegion((vm_offset_t)s->data, (size_t)blocks * BLOCK);
			e = hc_place(s, &c, (uint32_t)blocks * BLOCK);
			if (e == 0) {
				e = hc_ring(s);
			}
			if (e != 0) {
				hc_give(s);
				error = e;
				break;
			}
			q[tail % SLOTS].slot = s;
			q[tail % SLOTS].lba = (uint32_t)first;
			q[tail % SLOTS].blocks = (uint32_t)blocks;
			q[tail % SLOTS].skip = (uint32_t)skip;
			q[tail % SLOTS].take = (uint32_t)take;
			tail++;
			offset += take;
			src += take;
			len -= take;
		}
		if (head != tail) {
			typeof(q[0]) *e = &q[head % SLOTS];
			char what[48];
			int r;

			snprintf(what, sizeof(what), "write LUN %u, blocks %u..%u", lun, e->lba, e->lba + e->blocks - 1);
			r = hc_complete(e->slot, what, false);
			if (r == 0) {
				os_atomic_inc(&hc_requests, relaxed);
				os_atomic_add(&hc_bytes, (uint64_t)e->blocks * BLOCK, relaxed);
			} else if (error == 0) {
				error = r;
			}
			if (r != ETIMEDOUT) {
				hc_give(e->slot);
			}
			head++;
		}
	}
	return error;
}

/* ---- the proof, and the switches ---- */''',
     'ufshc_write'),
])

# ---------- hk_ufs.c ----------
patch('hk_ufs.c', [
    ('static bool ufs_native_mapped;\nstatic uint32_t ufs_native_luns;',
     'static bool ufs_native_mapped, ufs_native_direct_mode;\nstatic uint32_t ufs_native_luns;',
     'ufs_native_direct_mode global'),

    ('''	if (!ufs_ready || ufs_write_part < 0 || part != (uint32_t)ufs_write_part) {
		ufs_write_refused++;
		return EROFS;
	}''',
     '''	if ((!ufs_ready || ufs_write_part < 0 || part != (uint32_t)ufs_write_part) &&
	    !(ufs_native_direct_mode && ufs_native_on && ufs_lun[part] != 0xff &&
	      part == (uint32_t)ufs_write_part)) {
		ufs_write_refused++;
		return EROFS;
	}
	if (ufs_native_direct_mode && ufs_native_on) {
		int e;

		lck_mtx_lock(&ufs_write_mtx);
		e = ufshc_write(ufs_lun[part], ufs_lun_offset[part] + offset, src, len);
		if (e == 0) {
			ufs_writes++;
			ufs_write_bytes += len;
		} else {
			ufs_write_errors++;
		}
		lck_mtx_unlock(&ufs_write_mtx);
		return e;
	}''',
     'ufs_write native direct path'),

    ('''	ufs_store_from_args();

	if (!PE_parse_boot_argn("ufs_shared_pa", &pa, sizeof(pa)) || pa == 0) {''',
     '''	ufs_store_from_args();
	{
		uint32_t native_write = 0;

		if (PE_parse_boot_argn("ufs_native_write", &native_write, sizeof(native_write)) && native_write == 1) {
			ufs_native_direct_mode = true;
		}
		ufshc_set_write_enabled(ufs_native_direct_mode);
	}

	if (!PE_parse_boot_argn("ufs_shared_pa", &pa, sizeof(pa)) || pa == 0) {''',
     'ufs_native_write boot arg'),

    ('''	ufs_parts = ufs_page->parts;
	ufs_buffer_size = ufs_page->buffer_size;''',
     '''	/*
	 * This phone's UEFI publishes no UFS BlockIo handles at all, so the loader's part[] is empty.
	 * With ufs_native_write=1 and darwin_lba/darwin_blocks on the command line (the carved GPT is
	 * really on LUN 0), synthesize the darwin partition here so /dev/rufs_darwin exists and every
	 * byte of it is read and written by this kernel's own UFS host controller driver.
	 */
	if (ufs_native_direct_mode && ufs_page->parts == 0) {
		volatile struct loader_block_part *d = &ufs_page->part[0];

		memset((void *)d, 0, sizeof(*d));
		for (uint32_t k = 0; k < sizeof(d->name) && ufs_store_name[k] != 0; k++) {
			d->name[k] = ufs_store_name[k];
		}
		d->block_size = 4096;
		d->blocks = UFS_DARWIN_BLOCKS;
		d->start_lba = UFS_DARWIN_FIRST;
		d->unit = 0;
		d->lun = 0;
		d->flags = 0;
		ufs_page->parts = 1;
		ufs_page->write_part_plus_one = 1;
		ufs_page->write_first = UFS_WRITE_FIRST;
		printf("ufs: native write: %s at LBA %llu, %llu blocks of 4096 bytes (no UEFI handles)\\n",
		    ufs_store_name, UFS_DARWIN_FIRST, UFS_DARWIN_BLOCKS);
	}
	ufs_parts = ufs_page->parts;
	ufs_buffer_size = ufs_page->buffer_size;''',
     'synthesize darwin partition'),

    ('''		uint32_t mode = check, compare = 0;

		PE_parse_boot_argn("ufs_native_check", &compare, sizeof(compare));
		if (!ufshc_probe(&offer, mode == 2)) {''',
     '''		uint32_t mode = check, compare = 0;

		PE_parse_boot_argn("ufs_native_check", &compare, sizeof(compare));
		if (ufs_native_direct_mode) {
			uint8_t *hdr = kalloc_data(4096, Z_WAITOK);

			ufshc_set_luns(1u << 0);
			if (hdr == NULL || !ufshc_probe(&offer, false) || ufs_native_in(true) != 0 ||
			    ufshc_read(0, 4096, hdr, 4096) != 0 || memcmp(hdr, "EFI PART", 8) != 0) {
				printf("ufs: native: the direct UFS write path is not usable\\n");
				ufs_native_out("direct probe failed");
			} else {
				memset(ufs_lun, 0xff, sizeof(ufs_lun));
				ufs_lun[0] = 0;
				ufs_lun_offset[0] = UFS_DARWIN_FIRST * 4096;
				ufs_native_luns = 1;
				ufs_native_mapped = true;
				ufs_native_on = true;
				printf("ufs: native: LUN 0 GPT header read directly; %s reads and writes go through "
				    "this kernel's UFS driver\\n", ufs_store_name);
			}
			if (hdr != NULL) {
				kfree_data(hdr, 4096);
			}
			goto native_done;
		}
		if (!ufshc_probe(&offer, mode == 2)) {''',
     'direct native probe'),

    ('''			printf("ufs: this kernel's own UFS driver is not used: through the loader\\n");
		}
	}

	if (PE_parse_boot_argn("ufs_bench", &check, sizeof(check)) && check != 0) {''',
     '''			printf("ufs: this kernel's own UFS driver is not used: through the loader\\n");
		}
	}
native_done:

	if (PE_parse_boot_argn("ufs_bench", &check, sizeof(check)) && check != 0) {''',
     'native_done label'),
])

print('ALL PATCHES APPLIED')
