"""Procedural drawings for metrology input tests. No pre-existing photos or real names."""
import io,random,os
from pathlib import Path
def example(key):
 r=random.Random(110385+key*31);layout=key%8
 rows=[]
 for j in range(8):
  def fmt(x):
   return (str(int(x)) if unit=='um' else f'{x/1000:.3f}')
  unit='um' if (layout in (3,6) or (layout in (5,7) and r.random()<.45)) else 'mm'
  n=r.choice([5125,9000,12500,18000,25000,32000,40800,56800,82000,103120])+r.randrange(250)
  d=r.choice([4,5,8,10,15,26,44,75]);u=r.choice([5,10,13,17,25,50,80])
  v=r.choice([n-d-1,n-d,n-d+1,n,n+u-1,n+u,n+u+1,n-r.randrange(1,25),n+r.randrange(1,25)])
  if j==key%7 and key%5==2:v=None
  label='缺' if v is None else '边' if v in (n-d,n+u) else '外' if v<n-d or v>n+u else '内'
  rows.append([f'M{j+1:02}',unit,fmt(n),'-'+fmt(d),'+'+fmt(u),'?' if v is None else fmt(v),label])
 return rows
def render(key):
 from PIL import Image,ImageDraw,ImageFont
 r=random.Random(75282+key)
 layout=key%8
 raw=[z[:6] for z in example(key)]
 if layout>=4:r.shuffle(raw)
 if layout==7:raw=raw[::-1]
 size=(1190,726)
 im=Image.new('RGB',size,'#f8f9f6')
 g=ImageDraw.Draw(im)
 def font(s,latin=False):
  name=('consola' if latin else 'msyh') if os.name=='nt' else 'DejaVuSans'
  return ImageFont.truetype(('C:/Windows/Fonts/'+name+('.ttf' if latin else '.ttc')) if os.name=='nt' else (name+'.ttf'),s)
 def put(x,y,t,s=24,c='#1b293e',num=False):g.text((x,y),t,font=font(s,num),fill=c,anchor='lm')
 labels=['测点','单位','公称尺寸','下偏差','上偏差','本次实测','上次读数']
 cols=[[0,1,2,3,4,5],[0,2,5,4,3,1],[0,6,2,3,4,5,1],[0,2,3,4,5,1],[0,4,3,2,1,5],[0,1,5,2,3,4],[0,1,2,6,3,4,5],[0,2,5,6,1,4,3]][layout]
 color=['#153c55','#325262','#1c3551','#136965','#595f64','#394542','#534237','#624558'][layout]
 put(47,52,'尺寸检验记录   /   首件抽查',35)
 put(828,52,'模拟样表    QC-'+str(240000+key),23,color)
 put(47,116,['车削 · 轴承座','机加 · 轮毂','成形 · 端盖','铣削 · 底板','冲压 · 安装片','精磨 · 塞规','焊接 · 支架','装配 · 定位杆'][layout]+'      图纸 B4       样件 '+str(key%333+1)+' 号',22)
 put(765,116,'偏差以公称尺寸为基准',20)
 widths=[128,103,192,172,172,185,185]
 total=sum(widths[i] for i in cols);ratio=1100/total
 g.rectangle([44,154,1146,207],fill=color)
 x=44
 for col in cols:
  put(x+12,180,labels[col],23,'#ffffff')
  x+=int(widths[col]*ratio)
 for j,row in enumerate(raw):
  y=208+j*56
  if j%2==1:g.rectangle([44,y,1146,y+56],fill='#e8ebe9')
  x=44
  offset=r.choice([-2,1,5])
  old=str(int(row[2])+offset) if row[1]=='um' else f'{float(row[2])+offset*.001:.3f}'
  for col in cols:
   t=(row+[old])[col]
   if t=='?':t='—' if key%3==1 else ''
   if t=='um':t='μm'
   put(x+12,y+28,t,23 if layout in (2,7) else 26,'#273b50' if col!=6 else '#546270',col!=1 and layout not in (4,7))
   if layout not in (0,2,5):g.line([x,y,x,y+56],fill='#b3bdbf')
   x+=int(widths[col]*ratio)
  g.line([44,y+56,1146,y+56],fill='#bbc5c7')
 put(45,690,'模拟数据     本次实测栏为空时须补测，严禁沿用上次读数。',19,color)
 buf=io.BytesIO();im.save(buf,'PNG');return buf.getvalue()