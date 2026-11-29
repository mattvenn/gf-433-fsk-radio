"""2026-11-29: the four extracted-chain noise seeds that hit chain_x.py's 12 h timeout in the full run (the machine was
full and they ran 2-3x their 4.5 h estimate), rerun on the idle machine with a 30 h timeout. Same commands otherwise.
    nohup setsid python3 sim/sched.py sim/verify/jobs_rerun_noise.py --load 28 --out build/verify/rerun_noise \
        > build/verify/rerun_noise/sched.log 2>&1 &
"""
import os
import runpy

_J = {j['name']: j for j in runpy.run_path(os.path.join(os.path.dirname(__file__), 'jobs_full.py'))['JOBS']}
JOBS = []
for n in ('fsk_pex_tt_-110_n8_nf7.3_s5', 'fsk_pex_tt_-110_n8_nf7.3_s8', 'fsk_pex_tt_-112_n8_nf7.3_s1',
          'fsk_pex_tt_-112_n8_nf7.3_s2'):
    j = dict(_J[n], deps=[])
    j['cmd'] = j['cmd'].replace('python3 sim/verify/chain_x.py', 'CHAIN_TIMEOUT_H=30 python3 sim/verify/chain_x.py')
    assert 'CHAIN_TIMEOUT_H=30' in j['cmd']
    JOBS.append(j)
