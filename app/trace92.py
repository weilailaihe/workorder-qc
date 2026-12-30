"""Provenance declarations do not prove independence. Reject known overlap and reuse."""
import unicodedata, re,datetime as dt
from flow5 import Stop
from proof91 import verify as prior
from work7 import pack
def key(v):
    if not isinstance(v,str) or len(v)>80:raise Stop('来源编号无效')
    raw=unicodedata.normalize('NFKC',v).strip().casefold()
    if not re.fullmatch(r'[\w .-]+',raw):raise Stop('请使用字母、数字、汉字及常规分隔符')
    k=re.sub(r'[\W_]+','',raw)
    if not k or k in ('无','不详','未知','unknown','na','none','手录'):raise Stop('来源不明，请另取原始记录')
    return k
def verify(rows,bundle):
    meta=prior(rows,bundle)
    records=meta['rows']
    ids=[key(meta['root']),key(meta['recordRoot'])]
    if len(set(ids))<2:raise Stop('来源编号规范化后相同')
    lineage=bundle.get('lineage')
    # Earlier clients may submit evidence but cannot archive with just a legacy checkbox.
    if lineage is None:
        meta.update(assurance='旧格式，仅比对数值，须补充独立复测',recheck=True)
        return meta
    if not isinstance(lineage,dict) or lineage.get('capture')!='direct':raise Stop('抄件或未知来源无法独立核对，请取得量具直接导出记录')
    origins=[]
    for i,name in enumerate(('sheet','meter')):
        path=lineage.get(name)
        if not isinstance(path,list) or not 1<=len(path)<=8:raise Stop('请记录原始来源及中间转存编号')
        parts=[key(x) for x in path]
        if len(parts)!=len(set(parts)):raise Stop('来源链重复')
        origins.append({ids[i],*parts})
    if origins[0]&origins[1]:raise Stop('来源链有共同记录，需独立复测')
    if key(lineage.get('drawingRef')) in origins[0]|origins[1]:raise Stop('图纸须有单独的受控文件编号')
    meta.update(lineage=lineage,assurance='已比对申报来源，真实性待人工复核',recheck=True)
    return meta
def claims(proof):
    out={'source:'+key(proof['recordRoot'])}
    for r in proof['rows']:
        stamp=dt.datetime.fromisoformat(r['at']).astimezone(dt.timezone.utc).isoformat()
        # Ignore aliases, reformatted readings and changed serial numbers.
        out.add('sample:'+pack([key(r['gauge']),stamp,r['point']]))
    return out
def reserve(db,proof,work):
    import sqlite3,json
    keys=claims(proof)
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='source92'").fetchone():
        db.execute('CREATE TABLE source92 (k TEXT PRIMARY KEY,work TEXT NOT NULL)')
        for row in db.execute("SELECT id,data FROM orders WHERE json_extract(data,'$.proof91') IS NOT NULL"):
            p=json.loads(row['data'])['proof91']
            for k in claims(p):db.execute('INSERT OR IGNORE INTO source92 VALUES(?,?)',(k,row['id']))
    try:
        for k in keys:db.execute('INSERT INTO source92 VALUES(?,?)',(k,work))
    except sqlite3.IntegrityError:raise Stop('量具记录或同一时刻的测点已被占用，请复查原件')
def retest(proof,rounds,record,gauge,confirmed):
    first={key(row['gauge']) for row in proof['rows']}
    if key(gauge) in first:raise Stop('请由工程师换量具独立复测')
    sources={key(proof['root']),key(proof['recordRoot'])}
    if proof.get('lineage'):
        for name in ['sheet','meter']:sources.update(map(key,proof['lineage'][name]))
    sources.update(key(x['record']) for x in rounds)
    if key(record) in sources:raise Stop('复测记录与已有凭证重复')
    if confirmed is not True:raise Stop('请确认由工程师独立采集复测值并核实原件')
