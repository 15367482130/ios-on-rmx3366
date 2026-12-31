/* ---- read-only look at the apps SMMU for the storage's stream (Qualcomm: SID 0x80) ---- */

#define HC_APPS_SMMU_PHYS       0x15000000UL
#define HC_SMMU_SCR0            0x000
#define HC_SMMU_IDR0            0x020
#define HC_SMMU_IDR1            0x024
#define HC_SMMU_SGFSR           0x048
#define HC_SMMU_SGFSYNR0        0x050
#define HC_SMMU_SGFSYNR1        0x054
#define HC_SMMU_SMR(n)          (0x800 + 4 * (n))
#define HC_SMMU_S2CR(n)         (0xc00 + 4 * (n))
#define HC_SMMU_CBAR(n)         (4 * (n))
#define HC_SMMU_CBA2R(n)        (0x800 + 4 * (n))

static uint64_t
hc_phys_rd64(uint64_t pa)
{
	vm_offset_t va = ml_io_map_unmappable((vm_offset_t)(pa & ~0xfffull), 0x1000, VM_WIMG_WCOMB);
	uint64_t v;

	if (va == 0) {
		return ~0ull;
	}
	v = *(volatile uint64_t *)(va + (pa & 0xfff));
	ml_io_unmap(va, 0x1000);
	return v;
}

/*
 * One IOVA through a stage-1 4K table.  Returns the physical address mapped, or (1ull << 63) set:
 * bits 61:60 the level where it stopped (0..3), bits 59:0 the entry or a marker.
 */
static uint64_t
hc_smmu_walk_va(uint64_t ttbr0, uint32_t tcr, uint64_t iova)
{
	uint32_t tg = (tcr >> 14) & 3;
	int bits = 64 - (int)(tcr & 0x3f);
	int start;
	uint64_t table = ttbr0 & 0x0000fffffffff000ull;

	if (tg != 0) {
		return (1ull << 63) | (4ull << 60);     /* not a 4K granule */
	}
	start = bits > 39 ? 0 : bits > 30 ? 1 : bits > 21 ? 2 : 3;
	for (int lvl = start; lvl <= 3; lvl++) {
		unsigned shift = (unsigned)(12 + 9 * (3 - lvl));
		uint64_t idx = (iova >> shift) & 0x1ff;
		uint64_t ent;

		if (table < 0x80000000ull || table >= 0x400000000ull) {
			return (1ull << 63) | (5ull << 60);     /* table address is not RAM */
		}
		ent = hc_phys_rd64(table + idx * 8);
		if ((ent & 1) == 0) {
			return (1ull << 63) | ((uint64_t)lvl << 60) | (ent & 0x0fffffffffffffffu);
		}
		if (lvl == 3) {
			return (ent & 3) == 3 ? ((ent & 0x0000fffffffff000ull) | (iova & 0xfff)) : ((1ull << 63) | (6ull << 60));
		}
		if ((ent & 3) == 1) {
			uint64_t mask = (1ull << shift) - 1;

			return (ent & 0x0000fffffffff000ull & ~mask) | (iova & mask);
		}
		table = ent & 0x0000fffffffff000ull;
	}
	return (1ull << 63) | (7ull << 60);
}

static void
hc_smmu_look(uint64_t uefi_list, uint64_t area)
{
	extern uint32_t hk_display_context;
	vm_offset_t g = ml_io_map(HC_APPS_SMMU_PHYS, 0x2000);
	uint32_t scr0, idr0, idr1, matches, contexts, page, pages;
	bool seen[32] = { false };

	if (g == 0) {
		hc_say("ufs: smmu: no mapping\n");
		return;
	}
	scr0 = *(volatile uint32_t *)(g + HC_SMMU_SCR0);
	idr0 = *(volatile uint32_t *)(g + HC_SMMU_IDR0);
	idr1 = *(volatile uint32_t *)(g + HC_SMMU_IDR1);
	hc_say("ufs: smmu: scr0=%08x sgfsr=%08x idr0=%08x idr1=%08x\n", scr0,
	    *(volatile uint32_t *)(g + HC_SMMU_SGFSR), idr0, idr1);
	matches = idr0 & 0xff;
	contexts = idr1 & 0xff;
	page = (idr1 >> 31) ? 0x10000 : 0x1000;
	pages = 2u << ((idr1 >> 28) & 7);
	for (uint32_t n = 0; n < matches && HC_SMMU_SMR(n) < 0xc00; n++) {
		uint32_t smr = *(volatile uint32_t *)(g + HC_SMMU_SMR(n));
		uint32_t s2cr = *(volatile uint32_t *)(g + HC_SMMU_S2CR(n));
		uint32_t kind = (s2cr >> 16) & 3, ctx = s2cr & 0xff;

		if ((smr & (1u << 31)) == 0) {
			continue;
		}
		hc_say("ufs: smmu: smr[%u] stream=%x mask=%x s2cr=%08x\n", n, smr & 0x7fff, (smr >> 16) & 0x7fff, s2cr);
		if (kind == 0 && ctx < contexts && ctx < 32 && ctx != 4 && ctx != hk_display_context) {
			seen[ctx] = true;
		}
	}
	for (uint32_t ctx = 0; ctx < contexts && ctx < 32; ctx++) {
		vm_offset_t bank;
		uint32_t cbar, cba2r, sctlr, tcr, ttbr0_lo, ttbr0_hi;
		uint64_t ttbr0, u, a;

		if (!seen[ctx]) {
			continue;
		}
		bank = ml_io_map(HC_APPS_SMMU_PHYS + (pages + ctx) * page, 0x1000);
		cbar = *(volatile uint32_t *)(g + page + HC_SMMU_CBAR(ctx));
		cba2r = *(volatile uint32_t *)(g + page + HC_SMMU_CBA2R(ctx));
		if (bank == 0) {
			hc_say("ufs: smmu: ctx %u no bank (cbar %08x cba2r %08x)\n", ctx, cbar, cba2r);
			continue;
		}
		sctlr = *(volatile uint32_t *)(bank + 0x00);
		ttbr0_lo = *(volatile uint32_t *)(bank + 0x20);
		ttbr0_hi = *(volatile uint32_t *)(bank + 0x24);
		tcr = *(volatile uint32_t *)(bank + 0x30);
		ttbr0 = (uint64_t)ttbr0_hi << 32 | ttbr0_lo;
		if ((sctlr & 1) == 0 || ttbr0 == 0) {
			hc_say("ufs: smmu: ctx %u OFF cbar=%08x sctlr=%08x ttbr0=%llx tcr=%08x\n", ctx, cbar, sctlr, ttbr0,
			    tcr);
			continue;
		}
		u = hc_smmu_walk_va(ttbr0, tcr, uefi_list);
		a = hc_smmu_walk_va(ttbr0, tcr, area);
		hc_say("ufs: smmu: ctx %u ON cbar=%08x sctlr=%08x ttbr0=%llx tcr=%08x uefilist(%llx)=%llx area(%llx)=%llx\n",
		    ctx, cbar, sctlr, ttbr0, tcr, uefi_list, u, area, a);
	}
}

