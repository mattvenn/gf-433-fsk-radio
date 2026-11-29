"""2026-11-29: gap 2's NF 0 dB mutation at -110 dBm doubled to 16 seeds (jobs_chain.py): seeds 9-16, run after the full
run. fskpre_pex_tt is done, so no deps.
    mkdir -p build/verify/rerun_nf0 && nohup setsid python3 sim/sched.py sim/verify/jobs_rerun_nf0.py --load 28 \
        --out build/verify/rerun_nf0 > build/verify/rerun_nf0/sched.log 2>&1 &
"""
import os
import runpy

_J = {j['name']: j for j in runpy.run_path(os.path.join(os.path.dirname(__file__), 'jobs_full.py'))['JOBS']}
JOBS = [dict(_J[f'fsk_pex_tt_-110_n8_nf0_s{s}'], deps=[]) for s in range(9, 17)]
