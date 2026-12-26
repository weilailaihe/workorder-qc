from pathlib import Path
def read(p):return Path(p).read_text(encoding='utf-8-sig')
s=read('field.html')
head=s[:s.index('</style>')].replace('尺寸核对计时','工厂试用')
work=s[s.index('<div id=work'):s.index('<footer>')].replace('确认提交并停止计时','提交本单').replace('手工填写','原工具核对')
base=s[s.index("'use strict'"):s.index('let cases=[]')]
out=head+read('visit.tpl').replace('WORK_HERE',work).replace('BASE_HERE',base).replace('SCRIPT_HERE',read('visit.js'))
Path('visit.html').write_text(out,encoding='utf8')

