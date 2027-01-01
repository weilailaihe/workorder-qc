"""Run only offline checks, in separate processes. No dependency downloads."""

import os
from pathlib import Path
import runpy
import subprocess
import sys

from predict14 import frozen
from blind10 import guarded

ROOT = Path(__file__).resolve().parents[1]
checks = (
    'service72',
    'check8',
    'check91',
    'check92',
    'check93',
    'workflow81',
    'check14',
    'scopecheck14',
    'conditional14',
    'resolution14',
    'typedcheck14',
    'speechcheck14',
    'suppcheck14',
    'constraintcheck14',
    'clausecheck14',
    'jointcheck14',
    'decision14',
    'metamorphic14',
    'legacy14',
)


if __name__ == '__main__':
    guarded()
    os.environ.pop('QC14_RUNTIME', None)
    if not __debug__:
        raise RuntimeError('需要启用断言')
    os.chdir(ROOT)
    if len(sys.argv) > 1:
        task = sys.argv.pop()
        if task not in checks:
            raise ValueError('invalid test')
        runpy.run_path(str(ROOT / 'scripts' / (task + '.py')), run_name='__main__')
    else:
        print('v14.8 SHA256', frozen(), flush=True)
        for task in checks:
            print('Running', task, flush=True)
            subprocess.run(
                [sys.executable, '-E', '-B', '-X', 'utf8', str(Path(__file__).resolve()), task],
                check=True,
                env={**os.environ, 'QC_CAP': '0'},
            )
        print('All offline tests passed. New blind test still requires external data.')
