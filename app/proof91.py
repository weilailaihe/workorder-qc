"""Local metrology cross-check. The operator must still authenticate the input sources."""
import base64,csv,datetime as dt,hashlib,io,json,re,zipfile
from work7 import convert
from flow5 import Stop
FIELDS='part serial batch drawing effective point nominal minus plus critical gauge measured at root'.split()
def clean(s):
    if type(s) not in (str,int,float):raise ValueError('字段为空或类型不支持')
    v=str(s).strip()
    if not v or len(v)>60:raise ValueError('字段长度')
    return v
def parse_file(kind,blob):
    if len(blob)>350000:raise ValueError('最多350KB')
    if kind=='json':
        def pairs(a):
            if len(a)!=len(dict(a)):raise ValueError('重复字段')
            return dict(a)
        items=json.loads(blob.decode('utf-8-sig'),object_pairs_hook=pairs)
    else:
        if kind=='xlsx':
            import openpyxl
            with zipfile.ZipFile(io.BytesIO(blob)) as z:
                if sum(m.file_size for m in z.infolist())>4000000:raise ValueError('文件过大')
            w=openpyxl.load_workbook(io.BytesIO(blob),read_only=True,data_only=False,keep_links=False)
            try:
                if len(w.sheetnames)!=1:raise ValueError('必须为单工作表')
                a=w.active
                if not a.max_row or a.max_row>13 or a.max_column!=len(FIELDS):raise ValueError('行列范围')
                data=list(a.values)
            finally:w.close()
        elif kind=='csv':data=list(csv.reader(io.StringIO(blob.decode('utf-8-sig')),strict=True))
        else:raise ValueError('不支持的文件')
        if not data or list(data[0])!=FIELDS:raise ValueError('表头不符')
        items=[dict(zip(FIELDS,r,strict=True)) for r in data[1:]]
    return validate(items)
def validate(items):
    if type(items)!=list or not 1<=len(items)<=12:raise ValueError('1至12行')
    result=[]
    for j,item in enumerate(items):
        if type(item)!=dict or set(item)!=set(FIELDS):raise ValueError('字段不完整')
        r={k:clean(item[k]) for k in FIELDS}
        for k in 'part serial batch drawing point gauge root'.split():
            if not re.fullmatch(r'[A-Za-z0-9一-龥_.-]{1,40}',r[k]):raise ValueError('编号格式')
        if r['point']!=f'M{j+1:02}' or r['critical'] not in ('0','1'):raise ValueError('顺序或关键标识')
        date=dt.date.fromisoformat(r['effective'])
        when=dt.datetime.fromisoformat(r['at'])
        if when.tzinfo is None or when.date()<date:raise ValueError('图纸尚未生效或测量时间缺时区')
        for k in ('nominal','minus','plus','measured'):convert(r[k],'mm')
        if result and any(result[0][k]!=r[k] for k in ('part','serial','batch','drawing','effective','root')):raise ValueError('混用工件或图纸')
        result.append(r)
    return result
def risk(cells,um):
    if type(um)!=int or not 1<=um<=100:raise ValueError('预警带 1 至 100 μm')
    return any(not c or min(abs(c[-1]-c[-2]),abs(c[-1]-c[-3]))<=um or not c[-3]<c[-1]<c[-2] for c in cells)
def verify(rows,bundle):
    if not isinstance(bundle,dict):raise ValueError('缺少核对资料')
    items=validate(bundle['records'])
    if len(rows)!=len(items):raise Stop('测点数量不同，补齐原件')
    keys=('part','serial','batch','drawing','root')
    target={k:clean(bundle[k]) for k in keys}
    if any(k!='root' and items[0][k]!=target[k] for k in keys):raise Stop('型号、工件、批次或图纸版本不符')
    if target['root'].casefold()==items[0]['root'].casefold():raise Stop('来源相同，需另取原件')
    if bundle.get('checked') is not True:raise Stop('请核实量具来源与当前有效图纸')
    for row,it in zip(rows,items):
        p=it['point'];n=convert(it['nominal'],'mm')
        correct=[n-convert(it['minus'],'mm'),n+convert(it['plus'],'mm'),convert(it['measured'],'mm')]
        actual=[convert(y,'mm') for y in row]
        if actual[:2]!=correct[:2]:raise Stop(p+' 图纸限值不同，核对公差和单位')
        if actual[2]!=correct[2]:raise Stop(f"{p} 与量具相差 {abs(correct[2]-actual[2])} μm，暂停并复测")
    digest=hashlib.sha256(json.dumps(items,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    return dict(**target,recordRoot=items[0]['root'],sha256=digest,rows=items,verifiedAt=dt.datetime.now(dt.timezone.utc).isoformat(),manual=True)
def decode_file(obj):
    return parse_file(obj['format'],base64.b64decode(obj['file'],validate=True))

