"""Public prompt and response parser for the frozen simulation."""
from protocol import *
from verdict import FOCUS
def direct(rows):
 return SYSTEM+FOCUS+RULES+'每行独立。输入[行号,主题,已定位原文]，每项只返回行号紧跟一个结论字，例 1齐 2缺 3查。不得遗漏、合并或输出理由。\n'+compact([[i+1,*row]for i,row in enumerate(rows)])
def parse(raw,n):
 out={}
 if not isinstance(raw,str):return [None]*n
 for a,y in re.findall(r'(?<!\d)(\d{1,4})\s*[|:：.、\-]?\s*([齐缺查])',raw):
    k=int(a)-1
    if k in range(n):out[k]=y if k not in out else None
 return [out.get(i) for i in range(n)]
def reverse(rows):
 return SYSTEM+'你只校对改写是否篡改事实。按序号逐条对照两段。判断主体、数量、整批范围、签字人、是否执行、否定与未知是否忠实保留。允许省略无关的流水号或品名，不允许使结论失去确定性。返回每个序号加符号Y或N，Y忠实，N缺失关键条件、添加条件或改变含义。只返回形如1Y 2N 3Y。'+compact([[i+1,*row]for i,row in enumerate(rows)])
def faith(raw,n):
 out={}
 for a,y in re.findall(r'(?<!\d)(\d{1,4})\s*[|:：.、\-]?\s*([YN])',raw or ''):
    k=int(a)-1
    if k in range(n):out[k]=y if k not in out else None
 return [out.get(i)=='Y'for i in range(n)]
def voice(rows,style):
 return SYSTEM+'为模拟凭证做忠实转写，采用'+style+'表达。每项输入为序号、零件、事实。用自然中文，25至48字，不要在句末追加任何结论或处置意见，不得改变原件上的判断。保留关键数字、时点、角色、否定、书面签字与覆盖条件。不要合并行。严禁新条件、真实人名、地址、电话或网址。输出多行，每行序号、竖线、短句。'+compact([[i+1,*row]for i,row in enumerate(rows)])
def engine(batch):
 if not batch:return []
 raw=subprocess.check_output(['node',str(H/'infer.cjs')],input=''.join(compact(a)+'\n' for a in batch).encode(),timeout=135)
 out=[json.loads(x)for x in raw.splitlines()];assert len(out)==len(batch)
 return out
