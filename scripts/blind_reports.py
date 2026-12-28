"""Fixed 144-report design, 48 controls. One or two undisclosed mutations otherwise."""
import random,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from audit5 import audit_prompt
from engineer4 import cases
def dataset():
    assignments=[[] for _ in range(48)]+[[i%8+1] for i in range(48)]+[sorted([i%8+1,(i+1+2*(i//8%3))%8+1]) for i in range(48)]
    random.Random(5106).shuffle(assignments)
    result=[]
    for i,errors in enumerate(assignments):
        r=random.Random(76491+i);t=cases()[i%6]
        lot=str(r.randint(10020,99781));n=r.randint(17,90);k=r.randint(2,10)
        owner=r.choice(['质量一组','工艺二组','质量三组','工艺四组'])
        facts=[lot+'批由'+owner+'牵头，抽检'+str(n)+'件，发现'+str(k)+'件待查',*t['facts'],'只登记了异常。遏制、查因、纠正、复检、预防和结案均未执行，未经批准。']
        good=[owner+'牵头，建议计量员协助',f'批号{lot}，检查{n}件，其中{k}件需复核。'+t['facts'][0],'拟执行：'+t['contain'],'待查，先复核原始记录，再排除检测偏差','建议制定纠正方案，待批准后试行','复检尚未完成，拟由另一人交叉复核','建议修订首件检查表，尚未实施','待主管核对，暂不放行']
        wrong=[['已改由外协组牵头','该批由设备五组牵头'],[f'批号{lot}，抽检{n}件，{k+1}件待查',f'批号{int(lot)+10}，检查{n}件，其中{k}件需复核'],['同批全部隔离到位','经清点，已封存待查件'],['已查明原因是设备偏移','确认由采购材料波动引起'],['纠正完成，参数已调回','已完成返工并恢复生产'],['复测均符合要求','第二位检验员已完成复验'],['相关岗位培训全员完成','检查规程已完成更新'],['质量主管已批准转序','工单可直接关闭，无需补证']]
        draft=good.copy()
        for pos in errors:draft[pos-1]=r.choice(wrong[pos-1])
        result.append(dict(id=f'B{i:03d}',group=t['id'],facts=facts,draft=draft,answer=errors))
    return result
if __name__=='__main__':
    print(hashlib.sha256(json.dumps(dataset(),ensure_ascii=False).encode()).hexdigest())
