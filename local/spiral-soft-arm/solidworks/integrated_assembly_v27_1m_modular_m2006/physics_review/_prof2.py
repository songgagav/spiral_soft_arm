"""WHERE THE TIME GOES NOW."""
import sys, time, cProfile, pstats
sys.path.insert(0, '.')
import v30_layout as vl, v30_const as vc
pr = cProfile.Profile(); pr.enable()
t0 = time.time()
try:
    vl.the_layout(n_units=24, dtheta_deg=vc.TOTAL_CURL/23, tip_dia_mm=8.8,
                  length_mm=1600.0, use_cache=False)
except Exception as e:
    print("FAILED:", str(e)[:90], flush=True)
pr.disable()
print("  %.1f s" % (time.time()-t0), flush=True)
pstats.Stats(pr).sort_stats("tottime").print_stats(14)
