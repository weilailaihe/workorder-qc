"""Evidence adjudication is independently reproducible. Local adjudicators handle measurement and actions, without clearance authority."""

from concurrent.futures import ThreadPoolExecutor
import review13
from review106 import prompt, audit_group as core_audit
from ledger14 import Ledger
import action14, fusion14, settle14
from audit14 import assess, advise
from runtime14 import configured, MODEL, SHA
import equations16

engine = configured()


def deterministic(rows, draft):
    if len(draft) != 8 or not all(
        isinstance(x, str) and 0 < len(x) <= 350 for x in draft
    ):
        raise ValueError("需要八段正文")
    board = Ledger(rows)
    return board, assess(board, draft, review13.analyze(rows, draft))


def core_evaluate(rows, draft, engine, required=True):
    board, record = deterministic(rows, draft)
    from scope15 import apply, compile_checks

    record = apply(record, draft, compile_checks(board.points, draft))
    mapping = equations16.compile_all(board.points,draft)
    record = equations16.enroll(record,draft,mapping)
    # Only skip model work if all open sections were independently resolved.
    # Otherwise keep the entire previous evidence set for the specialist views.
    if record["manual"]:
        from relate15 import seal

        certified = equations16.enroll(seal(rows,draft,record),draft,mapping)
        if not certified["manual"]:
            return certified
    numerical = fusion14.route(record, draft)
    actions = action14.route(record, draft)
    if not numerical and not actions:
        return record
    result = record
    try:
        if engine is None:
            raise RuntimeError("本机语义引擎未配置")
        engine.start()
        if not required:
            from interactive14 import pipeline

            result = pipeline(engine, board, draft, record, numerical, actions)
            result["v14"].update(model=MODEL, sha256=SHA)
            return result
        if numerical:
            result = fusion14.deep(engine, board, draft, result)
        if actions:
            result = action14.verify(engine, board, draft, result)
        if len(board.points) <= 8 and settle14.eligible(result, draft):
            result = settle14.resolve(engine, board, draft, result)
    except Exception:
        if required:
            raise
        return advise(result, draft, {}, result["v14"].get("usage", {}), True)
    result["v14"].update(model=MODEL, sha256=SHA)
    return result


def evaluate(rows, draft, engine, required=True):
    from supplement14 import refine

    from constraint14 import audit

    from clauses14 import verify

    from joint14 import confirm

    from scope15 import apply, compile_checks

    result = confirm(
        rows,
        draft,
        verify(
            rows,
            draft,
            audit(
                rows,
                draft,
                refine(rows, draft, core_evaluate(rows, draft, engine, required)),
            ),
        ),
    )

    from relate15 import seal

    points = Ledger(rows).points
    final = seal(rows, draft, apply(result, draft, compile_checks(points,draft)))
    from observed16 import preserve
    return preserve(equations16.enroll(final,draft,equations16.compile_all(points,draft)),draft)


def analyze(rows, draft, scope=None, refresh=False):
    from interactive14 import memo

    return memo.invoke(evaluate, engine, rows, draft, scope, refresh)


def review(rows, draft):
    return analyze(rows, draft)["reasons"]


def audit_group(group, call):
    return core_audit(group, call, analyzer=analyze)


def predict_many(inputs, engine):
    with ThreadPoolExecutor(8) as pool:
        for result in pool.map(
            lambda x: evaluate(x["rows"], x["draft"], engine), inputs
        ):
            yield result
