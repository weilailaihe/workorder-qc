import tempfile,os,json,contextlib,io
from pathlib import Path
from unittest.mock import patch
from verify_live import main
with tempfile.TemporaryDirectory() as td,contextlib.chdir(td),patch.dict(os.environ,OPC_KEY='dummy-only',OPC_MODEL='mock',OPC_URL='https://opencsg.com/aigateway/v1/chat/completions'),patch('builtins.input',return_value='YES'),patch('app.requests.post') as post:
    def answer(url,**kw):
        from unittest.mock import Mock
        text=kw['json']['messages'][0]['content']
        label='划伤' if len(text)==2 and text[1]['image_url']['url'].startswith('data:image/jpeg;base64,') else '毛刺'
        return Mock(status_code=200,**{'json.return_value':dict(id='sensitive-123456',usage=dict(total_tokens=24,other='private'),choices=[dict(finish_reason="stop",message=dict(content=json.dumps(dict(kind=label,evidence='mock'))))])})
    post.side_effect=answer
    with contextlib.redirect_stdout(io.StringIO()):main()
    raw=next(Path('.').glob('*.jsonl')).read_text(encoding='utf8')
    rows=list(map(json.loads,raw.splitlines()))
    assert len(rows)==2 and all(r['match'] and r['request_tail']=='123456' and r['tokens']==dict(total_tokens=24) for r in rows)
    assert not any(t in raw for t in ('sensitive','private','dummy-only','base64'))
    print('PASS simulated text + image export, redaction; no network')
