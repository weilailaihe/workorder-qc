"""Fail closed before opening historical inputs. Check every result against a
manifest committed before running the candidate. An extra section is a miss.
"""

import json
from pathlib import Path
from predict14 import digest, frozen


def authorize(plan, questions, answers, prediction):
    def read(p):
        return json.loads(Path(p).read_bytes())

    proof = read(plan)
    q = read(questions)
    obj = read(prediction)
    if not (
        proof["code"] == frozen() == obj["code"]
        and proof["questions"] == digest(questions) == obj["inputs"]
        and proof["answers"] == digest(answers)
    ):
        raise ValueError("封存摘要不符")
    ids = [t["id"] for t in q]
    rows = obj["records"]
    a = read(answers)
    if (
        not ids
        or set(ids) != set(a)
        or len(set(ids)) != len(ids)
        or ids != [x["id"] for x in rows]
    ):
        raise ValueError("题号重复、缺失或乱序")
    errors = []
    pending = []
    for row in rows:
        key = row["id"]
        r = row["result"]
        if not r["needsHuman"] or r["v14"]["status"] not in ("local", "measured"):
            raise ValueError("审核未完成")
        if sorted(a[key]) != sorted(r["local"]):
            errors.append(key)
        if r["manual"]:
            pending.append(key)
    if errors:
        raise ValueError("新题风险段仍不匹配，停止历史回归 " + str(errors))
    return dict(documents=len(ids), manual=pending, predicted=digest(prediction))
