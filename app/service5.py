"""Stream local workflow events, with explicit per-run opt-in and bounded calls."""
import os,json,time,threading,requests
from flask import Response,stream_with_context
from gateways import MAIN
from flow5 import validate,workflow,Stop,gateway
_gate=threading.Lock()
def bounded(reserve,request=gateway):
    """At most one transient replay per stage. All attempts count against the run."""
    mutex=threading.Lock()
    used=0
    def invoke(*params):
        nonlocal used
        start=time.monotonic()
        for attempt in range(2):
            with mutex:
                if used>=9:raise Stop('本次请求配额用完，保留结果并转人工')
                reserve()
                used+=1
            try:
                output,trace=request(*params)
                return output,dict(trace,attempts=attempt+1,elapsed=round((time.monotonic()-start)*1000))
            except json.JSONDecodeError:
                if attempt:raise
            except requests.exceptions.HTTPError as err:
                if attempt or err.response is None or err.response.status_code not in (429,502,503,504):raise
                delay=err.response.headers.get('Retry-After','6')
                if not delay.isdigit() or int(delay)>20:raise
                time.sleep(max(2,int(delay)))
            except (requests.exceptions.ConnectTimeout,requests.exceptions.ReadTimeout):
                if attempt:raise
                time.sleep(2)
            except requests.exceptions.SSLError as err:
                if attempt or 'EOF' not in str(err) or 'CERTIFICATE' in str(err):raise
                time.sleep(3)
    return invoke
def live(args,role,calls,lock,fail,whole=False):
    if role!=0:return fail('仅检验员可创建分析任务',403)
    if args.get('consent') is not True:return fail('需要单次授权',403)
    if os.getenv('QC_ALLOW_AI')!='1' or os.getenv('OPC_URL',MAIN)!=MAIN or not os.getenv('OPC_KEY'):return fail('主站未启用，仍可使用本机复算',503)
    if whole:
        from team6 import parse_order,order_events
    try:obj=parse_order(args) if whole else validate(args)
    except Exception:return fail('请核对表号、列序、读数、工位和脱敏描述')
    advanced=args.get('advanced') is True
    if advanced and os.getenv('QC_ADVANCED')!='1':return fail('未启用向量模型及 Max，请取消增强选项',403)
    def reserve():
        with lock:
            t=time.monotonic()
            if len(calls)>=12 or sum(t-u<60 for u in calls)>=9:raise Stop('已达到调用上限，转人工复核')
            calls.append(t)
    invoke=bounded(reserve,gateway)
    def payload(event):return json.dumps(event,ensure_ascii=False)+'\n'
    def stream():
        if not _gate.acquire(False):
            yield payload(dict(step='hold',error='本机已有任务运行，请稍后重试'));return
        try:
            yield payload(dict(step='start',advanced=advanced))
            run=order_events if whole else workflow
            for event in run(obj,invoke,advanced):yield payload(event)
        except Stop as exc:yield payload(dict(step='hold',error=str(exc)))
        except Exception:yield payload(dict(step='hold',error='网关、超时或返回格式异常。保留已核资料，已发请求可能计费。'))
        finally:_gate.release()
    return Response(stream_with_context(stream()),mimetype='application/x-ndjson',headers={'Cache-Control':'no-store','X-Accel-Buffering':'no'})
