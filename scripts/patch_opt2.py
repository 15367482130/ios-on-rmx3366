R='/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7'
# var_store: precreate hk-air4
p='/root/work/instantnoodle-xnu/userland/src/var_store.c'
s=open(p).read()
if 'hk-air4' not in s:
    old='''static const char *cache_dirs[] = { "/private/var/hk-air", "/private/var/hk-air2", "/private/var/hk-air3" };
			for (unsigned ci = 0; ci < 3; ci++) {'''
    new='''static const char *cache_dirs[] = { "/private/var/hk-air", "/private/var/hk-air2", "/private/var/hk-air3", "/private/var/hk-air4" };
			for (unsigned ci = 0; ci < 4; ci++) {'''
    assert old in s
    s=s.replace(old,new,1)
    open(p,'w').write(s)
    print('patched var_store hk-air4')

# fold: move forward_module_variables before algebraic/deadcf/dce
p=R+'/src/compiler/air/air_to_nir.c'
s=open(p).read()
if '/* ORDER2 */' not in s:
    old='''      bool fp[7] = {0};
      NIR_PASS(fp[0], c->nir, nir_copy_prop); pt[0] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(fp[1], c->nir, nir_opt_constant_folding); pt[1] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(fp[2], c->nir, nir_opt_algebraic);   /* bcsel(true, x, y), which is not all constant */
      pt[2] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(fp[3], c->nir, nir_opt_remove_phis); pt[3] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(fp[4], c->nir, nir_opt_dead_cf); pt[4] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(fp[5], c->nir, nir_opt_dce); pt[5] += host_now_ms()-q0; q0 = host_now_ms();
      fp[6] = forward_module_variables(c); fw += host_now_ms()-q0;
      progress = fp[0] || fp[1] || fp[2] || fp[3] || fp[4] || fp[5] || fp[6];
      if (ap_dbg()) fprintf(ap_out(), "AIRDBG fold_iter i=%d ms=%.1f prog=%d%d%d%d%d%d%d\\n", host_iters, host_now_ms()-qi0, fp[0],fp[1],fp[2],fp[3],fp[4],fp[5],fp[6]);'''
    new='''      bool fp[7] = {0};
      /* ORDER2: forward module vars right after copy/const so its folds are cleaned in the same round */
      NIR_PASS(fp[0], c->nir, nir_copy_prop); pt[0] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(fp[1], c->nir, nir_opt_constant_folding); pt[1] += host_now_ms()-q0; q0 = host_now_ms();
      fp[6] = forward_module_variables(c); fw += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(fp[2], c->nir, nir_opt_algebraic);   /* bcsel(true, x, y), which is not all constant */
      pt[2] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(fp[3], c->nir, nir_opt_remove_phis); pt[3] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(fp[4], c->nir, nir_opt_dead_cf); pt[4] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(fp[5], c->nir, nir_opt_dce); pt[5] += host_now_ms()-q0; q0 = host_now_ms();
      progress = fp[0] || fp[1] || fp[2] || fp[3] || fp[4] || fp[5] || fp[6];
      if (ap_dbg()) fprintf(ap_out(), "AIRDBG fold_iter i=%d ms=%.1f prog=%d%d%d%d%d%d%d\\n", host_iters, host_now_ms()-qi0, fp[0],fp[1],fp[2],fp[3],fp[4],fp[5],fp[6]);'''
    assert old in s
    s=s.replace(old,new,1)
    open(p,'w').write(s)
    open('/root/work/instantnoodle-xnu/tools/mesa/air/air_to_nir.c','w').write(s)
    print('patched fold order')
