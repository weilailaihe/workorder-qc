"""Score-free prediction CLI. Input schema contains no reference labels or answer directory."""

from pathlib import Path
import os, sys, hashlib, json, time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'app'))
from runtime14 import Server, digest
import review14


def guard(event, args):
    if event == 'socket.connect':
        addr = args[1]
        if not isinstance(addr, tuple) or addr[0] != '127.0.0.1':
            raise RuntimeError('仅允许本机推理')
    if event in ('socket.getaddrinfo', 'socket.sendto') and args[0] not in ('127.0.0.1', 'localhost'):
        raise RuntimeError('外部连接已禁用')


def frozen():
    lock = ROOT / 'freeze14.json'
    spec = json.loads(lock.read_bytes())
    actual = {
        x.relative_to(ROOT).as_posix() for sub in ['app', 'scripts'] for x in (ROOT / sub).rglob('*.py')
    }
    if {k for k in spec if k.endswith('.py')} != actual:
        raise ValueError('程序清单不符')
    for k, v in spec.items():
        if digest(ROOT / k) != v:
            raise ValueError('冻结文件已变更 ' + k)
    return digest(lock)


def packed(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode()


def sealed(home, src, dest, lock):
    if dest.exists():
        raise FileExistsError(dest)
    if lock != frozen():
        raise ValueError('代码摘要不符')
    raw = src.read_bytes()
    qs = json.loads(raw)
    if not all(set(q) == {'id', 'rows', 'draft'} for q in qs) or len(qs) != len(
        set(q['id'] for q in qs)
    ):
        raise ValueError('输入仅允许唯一编号、原表、八段草稿')
    engine = Server(home)
    sys.addaudithook(guard)
    start = time.monotonic()
    records = []
    try:
        engine.start()
        docs = [dict(rows=q['rows'], draft=q['draft']) for q in qs]
        for i, z in enumerate(review14.predict_many(docs, engine)):
            if z['v14']['status'] == 'unavailable' or not z['needsHuman']:
                raise RuntimeError('审核不可用')
            records.append(dict(id=qs[i]['id'], result=z))
            if (i + 1) % 20 == 0:
                print(i + 1, round(time.monotonic() - start, 1), flush=True)
    finally:
        engine.close()
    if frozen() != lock or src.read_bytes() != raw:
        raise ValueError('运行期间输入或程序改变')
    blob = packed(dict(code=lock, inputs=hashlib.sha256(raw).hexdigest(), records=records))
    with dest.open('xb') as f:
        f.write(blob)
    print('sealed', digest(dest), flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('必须启用断言')
    os.environ.update(QC_CAP='0', QC_ALLOW_AI='0')
    sealed(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4])
