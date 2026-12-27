"""Render the 19 observed grid points as an offline looping chart with Pillow."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import csv
root=Path(__file__).resolve().parent
with (root/'grid.csv').open() as file:
    rows=[r for r in csv.DictReader(file) if r['method']=='Forest' and r['component']=='net']
assert len(rows)==19
ink='#142e47';teal='#007462';muted='#48627b';pale='#d8e8f1';orange='#bf491b'
def font(size,bold):
    for name in (['Arial Bold.ttf','DejaVuSans-Bold.ttf'] if bold else ['Arial.ttf','DejaVuSans.ttf']):
        try:return ImageFont.truetype(name,size)
        except OSError:pass
    raise OSError('Install Arial or DejaVu Sans')
def frame(i):
    im=Image.new('RGB',(1080,530),'#fbfcfd')
    g=ImageDraw.Draw(im)
    def txt(x,y,t,s,c=ink,b=False,anchor='la'):
        g.text((x,y),t,font=font(s,b),fill=c,anchor=anchor)
    g.rectangle((0,0,1080,120),fill=ink)
    txt(43,22,'QUEUEPRISM    /    WINE QUALITY                                      RANDOM FOREST  vs.  LOGISTIC',18,'#83e2d1',True)
    txt(42,58,'How many more targets can the same team catch?',38,'white',True)
    txt(44,146,'Extra catches per 1,000 requests',21,ink,True)
    def xy(j,key):return (86+34*j,378-8*float(rows[j][key]))
    g.polygon([xy(j,'band_high') for j in range(19)]+[xy(j,'band_low') for j in reversed(range(19))],fill=pale)
    for tick in [-5,0,5,10,15,20]:
        y=378-8*tick
        g.line((86,y,700,y),fill=muted if not tick else '#c3d2df',width=1)
        txt(71,y,str(tick),17,muted,anchor='rm')
    for j in range(0,19,2):
        txt(86+j*34,456,f"{float(rows[j]['budget']):.0%}",16,muted,anchor='mm')
    g.line([xy(j,'gain') for j in range(19)],fill=teal,width=4)
    x,y=xy(i,'gain')
    g.line((x,191,x,436),fill=orange,width=2)
    g.ellipse((x-9,y-9,x+9,y+9),fill=orange,outline='white',width=2)
    r=rows[i]
    txt(760,175,'REVIEW BUDGET',17,muted,True)
    txt(758,199,f"{float(r['budget'])*100:g}%",42,ink,True)
    txt(760,271,'NET GAIN / 1,000',17,muted,True)
    txt(758,295,f"{float(r['gain']):+.2f}",48,teal,True)
    txt(760,371,'95% SIMULTANEOUS BAND',16,muted,True)
    txt(760,398,f"[{float(r['band_low']):.2f}, {float(r['band_high']):.2f}]",26,ink,True)
    txt(43,493,'Review budget   ·   6,497 records   ·   2,000 grouped draws   ·   UCI Wine Quality (CC BY 4.0)',17,muted)
    return im
seq=list(range(8,19))+list(range(8))
frames=[frame(i) for i in seq]
frames[0].save(root/'budget.gif',save_all=True,append_images=frames[1:],duration=[1700 if i==8 else 850 if i in (0,18) else 360 for i in seq],loop=0)
