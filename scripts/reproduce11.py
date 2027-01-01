"""Run only offline checks, in separate processes. No dependency downloads."""

import os
from pathlib import Path
import runpy
import subprocess
import sys

from blind11 import frozen, guarded

ROOT = Path(__file__).resolve().parents[1]
checks = ('service72', 'check8', 'check91', 'check92', 'check93', 'workflow81', 'check11', 'check106')


if __name__ == '__main__':
    guarded()
    if not __debug__:
        raise RuntimeError('需要启用断言')
    os.chdir(ROOT)
    if len(sys.argv) > 1:
        task = sys.argv.pop()
        if task not in checks:
            raise ValueError('invalid test')
        runpy.run_path(str(ROOT / 'scripts' / (task + '.py')), run_name='__main__')
    else:
        print('v11.0 SHA256', frozen(), flush=True)
        for task in checks:
            print('Running', task, flush=True)
            subprocess.run(
                [sys.executable, '-E', '-B', '-X', 'utf8', str(Path(__file__).resolve()), task],
                check=True,
                env={**os.environ, 'QC_CAP': '0'},
            )
        print('All offline tests passed. New blind test still requires external data.')
