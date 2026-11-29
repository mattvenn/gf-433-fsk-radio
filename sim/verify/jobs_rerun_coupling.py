"""2026-11-29: gap 5's coupling mutation with a signal (sim/verify/tile_verify.py, fsk_c_tt_-105_n4 and
mut_fsk_ccoup_-105), run after the full run: the no-input mutation (mut_rx0_ccoup) cannot fail. rxset_c_tt and
coupling_budget are done, so no deps.
    mkdir -p build/verify/rerun_coupling && nohup setsid python3 sim/sched.py sim/verify/jobs_rerun_coupling.py \
        --load 28 --out build/verify/rerun_coupling > build/verify/rerun_coupling/sched.log 2>&1 &
"""
import os
import runpy

_J = {j['name']: j for j in runpy.run_path(os.path.join(os.path.dirname(__file__), 'jobs_full.py'))['JOBS']}
JOBS = [dict(_J[n], deps=[]) for n in ('fsk_c_tt_-105_n4', 'mut_fsk_ccoup_-105')]
