"""Run only localhost endpoints. Do not load user keys or make model requests."""
import os,sys,webbrowser,threading
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
os.environ['QC_TRIAL_LOCAL']='1'
for key in ('OPC_KEY','OPC_MODEL','YANCHENG_API_KEY','OPC_URL','QC_COMMUNITY_KEY','QC_COMMUNITY_URL'):os.environ.pop(key,None)
import requests
def disabled(*args,**kwargs):raise RuntimeError('试点模式禁用 requests 网络调用')
requests.sessions.Session.request=disabled
from app import app
app.config['DB']=str(Path('local-trial.db').resolve())
if __name__=='__main__':
    from werkzeug.serving import make_server
    server=make_server('127.0.0.1',5189,app,threaded=True)
    print('本机试点模式 · 不读取主站凭据 · 在线模型已禁用 · 请仅用已获授权的脱敏输入')
    threading.Timer(1.0,lambda:webbrowser.open('http://127.0.0.1:5189/trial')).start()
    server.serve_forever()

