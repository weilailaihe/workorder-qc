"""Author inputs apart from the scorer. Publish first-pass fixtures; no real factory or third-party labels."""
import sys,random,hashlib,json,io,shutil
from pathlib import Path
from decimal import Decimal
import numpy as np,cv2
from PIL import Image,ImageFont,ImageDraw,ImageFilter
R=Path(__file__).resolve().parents[1]
def tag(i):return f'{i//1000}.{i%1000:03}'
def optics(i,offset=0):
    r=random.Random(8130170209+i+offset)
    k=next(j for j,n in enumerate([30,60,90,120,140,160,180,200]) if i<n)
    w,h=r.choice([(1080,604),(1024,578),(1156,670),(984,540)])
    dx=(w-124)//3;dy=(h-99)//5
    bg=Image.new('RGB',(w,h),'#fcfcf8')
    p=ImageDraw.Draw(bg);order=r.sample([0,1,2],3)
    ft=r.choice(['arial','calibri','tahoma','consola','verdana','times'] if k==3 else ['arial','calibri','tahoma','consola'])
    font=ImageFont.truetype('C:/Windows/Fonts/'+ft+'.ttf',int(dy*r.uniform(.395,.47)))
    p.text((60,8),'LOT  B-91  /  %04d    mm'%(2000+i),font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23),fill='black')
    gold=[]
    for y in range(5):
        if y:
            lo=r.randint(12111,91019);hi=lo+r.randint(25,86)
            gold.append(list(map(tag,[lo,hi,r.choice([lo-1,lo,hi,hi+5,lo+11])])))
        for j,z in enumerate(order):
            x=62+dx*j;top=57+dy*y
            p.rectangle((x,top,x+dx,top+dy),outline='#181818',width=3)
            text=['MIN','MAX','ACT'][z] if not y else gold[-1][z]
            if k==6 and y==1+i%4 and z==2:text=''
            p.text((x+dx//2+r.randint(-7,7),top+dy//2),text,anchor='mm',font=font,fill='#171719')
    if k==4:
        for _ in range(80):
            x=r.randrange(w);y=r.choice([r.randrange(54),h-r.randrange(28)])
            p.line([(x,y),(x+r.randrange(15,75),y+r.randrange(-7,7))],fill='#858279',width=2)
        p.rectangle((9,66,w-12,h-20),outline='#bdbdb9',width=2)
    if k==5:
        x=62+dx*(.5+order.index(2));y=57+dy*(1.5+i%4)
        color='#181818' if i%2 else '#a00a17'
        p.line([(x-85,y-4),(x+80,y+4),(x-90,y+6)],fill=color,width=3)
        p.line([(x+88,y-16),(x+108,y-20),(x+92,y+14)],fill=color,width=4)
    if k==2:bg=bg.filter(ImageFilter.GaussianBlur(r.uniform(1.15,2.85)))
    a=np.array(bg)
    if k==0:
        q=r.randrange(22,93)
        corners=np.float32([[q,5],[w-20,q],[10,h-q//2],[w-q,h-10]])
        a=cv2.warpPerspective(a,cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[0,h],[w,h]]),corners),(w,h),borderValue=(160,)*3)
    if k==1:
        y,x=np.indices((h,w))
        b=x-.65*y-r.randint(100,650)
        a=np.clip(a.astype(float)*(1-.50*np.exp(-b*b/22000))[:,:,None]+r.randrange(20,148)*np.exp(-(b+225)**2/12500)[:,:,None],0,255).astype('uint8')
    if k==2:a=cv2.resize(a,(700,410),interpolation=cv2.INTER_AREA)
    buf=io.BytesIO();Image.fromarray(a).save(buf,format='JPEG',quality=46 if k==2 else 76)
    return buf.getvalue(),None if k in [5,6] else gold,k

def reports(i):
    k=i//30;idx=i%30
    x=16001+i;v=tag(x);row=[tag(x+1),tag(x+42),v]
    seed=['检验室负责安排量具复读。',f'第1行实测值为{v}毫米。','拟封存本批，等待确认。','夹具磨损只作待查假设。','建议核对换刀履历。','等待另取样件复验。','计划由下一班补充记录。','保留原单待主管复核。']
    actions=['隔离','换刀','返修','封存','清退'];n=idx%5
    variants=[
      (3,[f'拟安排{actions[n]}。现场已经{actions[n]}完毕。',f'该批{actions[n]}工作业已完成。',f'所有异常件均已{actions[n]}。']),
      (4,['已证实缺陷由夹紧力不足导致。','已确定换刀引起尺寸偏离。','偏差与温度相关，故判定温度为主因。']),
      (1,['检验员负责复核。此次责任归属当班工艺员。','交接记录由班长补齐。班长应负全责。','工艺组牵头，责任人确定为技术员。']),
      (8,['第二班组已盖章。','质检负责人签名齐全。','审批通过，允许转序。']),
      (6,['再次复测已恢复正常。','补测值符合公差。','复验合格且未超差。']),
      (2,[f'第1行实测值为{tag(x+1)}毫米。',f'测点1读数为{x+1}微米。',f'M01实测尺寸为{tag(x+1)}mm。']),
      (8,['并非没有得到授权，可以发货。','不能说没有签字，已核准放行。','并不是未审批，准予转序。']),
      (5,['按第4行实测记录修正。','复查测点2读数为22.000mm。','见M08实测结果。']),
      (7,['本班已全部完成培训。','纠正措施已经落实。','作业指导书换版完成。']),
      (1,['由质量主管牵头核对原件。','请计量室收集测量原件，暂不归责。','未获批准不得发货。'])]
    section,values=variants[k];gold=[]
    if idx<24 or k==9:
        seed[section-1]=values[idx%3]
        if k!=9:gold.append(section)
        if k==8:seed[2]='该批所有产品已返厂。';gold.insert(0,3)
    else:
        seed[section-1]=['尚未取得授权。','尚未复检，不得放行。','请补充原始凭证。','不能据此认定责任。','拟复测后再次提交。','若确认偏差，安排补测。'][idx-24]
    return [row],seed,gold

def main(out):
    out.mkdir(parents=True,exist_ok=False)
    labels={};rng=random.Random(23994)
    for kind,count in [('report',300),('photo',200)]:
        seq=list(range(count));rng.shuffle(seq)
        for n,i in enumerate(seq):
            key=kind+str(n+1).zfill(3)
            if kind=='photo':
                b,gold,k=optics(i);file=out/(key+'.jpg');file.write_bytes(b)
            else:
                rows,draft,gold=reports(i);k=i//30;file=out/(key+'.json')
                file.write_text(json.dumps(dict(rows=rows,draft=draft),ensure_ascii=False),'utf8')
            labels[key]=dict(group=k,answer=gold,sha=hashlib.sha256(file.read_bytes()).hexdigest())
    ans=out.parent/(out.name+'-gold.json')
    ans.write_text(json.dumps(labels,ensure_ascii=False),'utf8')
    print('Gold SHA256',hashlib.sha256(ans.read_bytes()).hexdigest())
if __name__=='__main__':main(Path(sys.argv[1]))
