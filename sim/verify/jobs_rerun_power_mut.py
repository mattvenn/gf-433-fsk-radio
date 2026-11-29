"""2026-11-29: the two power-grid mutations, retargeted at the TX driver's VDPWR feed (sim/power/jobs.py), rerun after
the full run. The real grid's results (pw_mesh_p0.5, pw_pg_rdson) are kept, so only the mutated mesh and solve run.
    mkdir -p build/verify/rerun_power_mut && nohup setsid python3 sim/sched.py sim/verify/jobs_rerun_power_mut.py \
        --load 28 --out build/verify/rerun_power_mut > build/verify/rerun_power_mut/sched.log 2>&1 &
"""
import os
import runpy

_J = {j['name']: j for j in runpy.run_path(os.path.join(os.path.dirname(__file__), 'jobs_full.py'))['JOBS']}
JOBS = []
for t in ('mut_via', 'mut_narrow'):
    JOBS.append(dict(_J[f'pw_mesh_{t}'], deps=[]))
    JOBS.append(dict(_J[f'pw_solve_p0.5_{t}'], deps=[f'pw_mesh_{t}']))
