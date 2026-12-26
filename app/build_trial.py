from pathlib import Path
import json
root=Path(__file__).parent
def build():
    data={k:json.loads((root/f).read_text(encoding='utf-8-sig')) for k,f in [('cross','crossline.json'),('ext','external.json'),('speed','speed.json')]}
    (root/'trial.html').write_text((root/'trial.tpl').read_text(encoding='utf-8-sig').replace('DATA_HERE',json.dumps(data).replace('<',r'\u003c')),encoding='utf8')
if __name__=='__main__':build()

