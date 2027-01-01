"""Interactive only. Evaluation never reads this in-memory result cache."""

import hashlib, json, threading, time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import panel14, action14, fusion14, settle14


class Memo:
    """Bounded, process-local and scoped to the exact inputs and engine.
    Reuse successful judgments only. Never cache a release or approval.
    """

    def __init__(self, ttl=300, capacity=16, timer=time.monotonic):
        self.ttl = ttl
        self.capacity = capacity
        self.timer = timer
        self.mu = threading.Lock()
        self.items = OrderedDict()
        self.owner = None

    def clear(self):
        with self.mu:
            self.items.clear()
            self.owner = None

    def invoke(self, fn, engine, rows, draft, scope, refresh=False):
        if not scope or not engine:
            return fn(rows, draft, engine, False)
        key = hashlib.sha256(
            json.dumps(
                [scope, rows, draft],
                ensure_ascii=False,
                sort_keys=True,
                separators=(',', ':'),
                allow_nan=False,
            ).encode()
        ).digest()
        with self.mu:
            if self.owner is not engine:
                self.items.clear()
                self.owner = engine
            now = self.timer()
            for k in [k for k, (t, r) in self.items.items() if now - t >= self.ttl]:
                del self.items[k]
            if refresh:
                self.items.pop(key, None)
            elif key in self.items:
                stamp, answer = self.items[key]
                self.items.move_to_end(key)
                result = deepcopy(answer)
                result['v14'].update(reused=True, ageSeconds=int(now - stamp))
                return result
        result = fn(rows, draft, engine, False)
        info = result['v14']
        info.update(reused=False)
        if (
            result['needsHuman']
            and info['status'] == 'local'
            and info.get('focusStatus') not in ('invalid', 'partial')
            and info.get('reviewStatus') != 'invalid'
        ):
            with self.mu:
                if self.owner is engine:
                    self.items[key] = (self.timer(), deepcopy(result))
                    self.items.move_to_end(key)
                    while len(self.items) > self.capacity:
                        self.items.popitem(last=False)
        return result


# Server capacity is eight slots. Cap the number of simultaneous callers.
limit = threading.BoundedSemaphore(2)
memo = Memo()


def pipeline(engine, board, draft, record, numerical, actions):
    """Run independent input views together. Apply decisions in the same order as batch."""
    start = time.monotonic()
    with limit, ThreadPoolExecutor(3) as pool:
        measure = pool.submit(fusion14.deep, engine, board, draft, record) if numerical else None
        events = pool.submit(action14.verify, engine, board, draft, record) if actions else None
        extra = (
            pool.submit(panel14.audit, engine, board, draft, False)
            if len(board.points) <= 8 and settle14.eligible(record, draft)
            else None
        )
        out = record
        failures = []
        if measure:
            try:
                out = measure.result()
            except Exception:
                failures.append('测量')
        if events:
            try:
                vote = events.result()['v14']
                out = action14.merge(draft, out, vote['actions'])
                out['v14']['usage'] = dict(out['v14'].get('usage', {}), actions=vote['usage']['actions'])
            except Exception:
                failures.append('处置')
        if failures:
            from audit14 import advise

            out = advise(out, draft, {}, out['v14'].get('usage', {}), True)
            out['v14']['failures'] = failures
        elif len(board.points) <= 8 and settle14.eligible(out, draft):
            try:
                out = settle14.resolve(engine, board, draft, out, initial=extra)
            except Exception:
                from audit14 import advise

                out = advise(out, draft, {}, out['v14'].get('usage', {}), True)
                out['v14']['failures'] = ['全文或分段']
        out['v14'].update(
            parallelViews=sum(x is not None for x in [measure, events, extra]),
            elapsedSeconds=round(time.monotonic() - start, 2),
        )
        assert out['needsHuman']
        return out
