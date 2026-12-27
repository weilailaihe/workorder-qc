from PIL import Image
from pathlib import Path
import shutil
Path('tile').mkdir(exist_ok=True)
for f in Path('cards').glob('*.jpg'):
    p=Image.open(f).resize((1120,600),Image.Resampling.BILINEAR)
    a=Image.new('RGB',(960,432),'white')
    for i in range(6):
        for j in range(4):
            x=256+j*240;y=180+i*72
            a.paste(p.crop((x-104,y-31,x+104,y+31)),(j*240+16,i*72+5))
    a.save('tile/'+f.stem+'.png')
