"""New internal exercises of the third-party protocol. Remains developer-authored."""
from tasks91 import optics,tag
from pathlib import Path
import sys,json,hashlib
out=Path(sys.argv[1]);out.mkdir(exist_ok=False)
inputs=[];answers=[]
for i in range(50):
    raw,g,_=optics(4*i,8017339)
    key='P'+str(i+1)
    (out/(key+'.jpg')).write_bytes(raw)
    inputs.append(dict(id=key,image=key+'.jpg'));answers.append(dict(id=key,gold=g))
for i in range(100):
    x=45130+3*i;key='T'+str(i+1)
    d=['现场班组负责保存原件。','本次首检值为'+tag(x)+'毫米。','暂存待查。','工装偏移有待验证。','拟复查夹具定位。','请安排复测。','建议更新抽查清单。','等待主管审核。']
    j=i%10
    n,line=[(3,'产品业已隔离。'),(4,'根因已确认为工件变形。'),(6,'复验结果全部达标。'),(8,'获准转入下道工序。'),(8,'主管签字手续完毕。'),(6,'重测后尺寸已恢复。'),(5,'工装调换工作现已办妥。'),(1,'请质量主管组织评审。'),(3,'建议封存，等待复核。'),(8,'未获授权，禁止交付。')][j]
    d[n-1]=line
    inputs.append(dict(id=key,rows=[[tag(x+1),tag(x+26),tag(x)]],draft=d));answers.append(dict(id=key,gold=[n] if j<7 else []))
for k,data in [('inputs',inputs),('gold',answers)]:
    f=out/(k+'.json');f.write_text(json.dumps(data,ensure_ascii=False),'utf8');print(k,hashlib.sha256(f.read_bytes()).hexdigest())
