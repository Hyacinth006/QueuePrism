"""Regenerate README charts from the checked Wine logs with Pillow."""
import ast
import re
from pathlib import Path
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
AUDIT = HERE.parent / 'audit'
INK, MUTED, GREEN, BLUE, RUST = '#142e47', '#47617a', '#007462', '#285794', '#ae421b'
LIGHT, PALE = '#e1eaf1', '#f6f9fc'


@lru_cache(None)
def font(size, bold):
    for family in (('Arial Bold.ttf', 'DejaVuSans-Bold.ttf') if bold else
                   ('Arial.ttf', 'DejaVuSans.ttf')):
        try:
            return ImageFont.truetype(family, size)
        except OSError:
            continue
    raise OSError('Install Arial or DejaVu Sans')


class Chart:
    def __init__(self, height, title, subtitle):
        self.im = Image.new('RGB', (1200, height), PALE)
        self.draw = ImageDraw.Draw(self.im)
        self.label(46, 52, title, 39, INK, True)
        self.label(47, 103, subtitle, 24)

    def label(self, x, y, text, size=24, color=MUTED, bold=False, anchor='lm'):
        face = font(size, bold)
        left, top, right, bottom = self.draw.textbbox((x, y), text, font=face, anchor=anchor)
        assert 0 <= left < right <= self.im.width and 0 <= top < bottom <= self.im.height
        self.draw.text((x, y), text, fill=color, font=face, anchor=anchor)

    def save(self, stem):
        self.im.save(HERE / (stem + '.png'), optimize=True)


def compare(data):
    b, f, w = (data[k] for k in ('Logistic', 'Forest', 'WithinRank'))
    n = b[0]['review']
    common = b[0]['caught'] - f[0]['lost']
    assert common + f[0]['gained'] == f[0]['caught']
    c = Chart(374, 'Which targets entered review?',
              f'Both methods review {n:,} records. The bars count targets among those records.')
    for i, (row, name, color) in enumerate([(b, 'Logistic', RUST), (f, 'Forest', GREEN)]):
        y = 184 + i*90
        total = row[0]['caught']
        x, end = 214 + round(common*.65), 214 + round(total*.65)
        c.label(46, y, name, 27, INK, True)
        c.draw.rectangle((214, y-31, x, y+31), INK)
        c.draw.rectangle((x+3, y-31, end, y+31), color)
        c.label(236, y, f'{common:,} in both', 25, 'white', True)
        c.label((x+end)//2, y, f'{total-common} only', 23, 'white', True, 'mm')
        c.label(1153, y, f'{total:,}', 32, INK, True, 'rm')
    c.label(214, 340, f"{f[0]['gained']} gained   −   {f[0]['lost']} lost   =   {f[1]['net']} extra targets", 26, GREEN, True)
    c.save('turnover')

    c = Chart(400, 'Where did the extra catches come from?',
              'Each path changes one decision at a time. Both end with the same forest queue.')
    for i, (key, name, first, second) in enumerate([
        ('ranking_only', 'Ranking first', GREEN, BLUE),
        ('quota_only', 'Allocation first', BLUE, GREEN)]):
        y = 177 + i*86
        c.label(46, y, name, 26, INK, True)
        a = f[1]['base']
        for j, v in enumerate([a, f[1][key], f[1]['both']]):
            x = 364 + j*345
            if j:
                color = first if j==1 else second
                c.draw.line((x-268,y,x-86,y), LIGHT, 5)
                c.draw.polygon([(x-91,y-9),(x-76,y),(x-91,y+9)],color)
                delta = v - (a if j==1 else f[1][key])
                c.draw.rounded_rectangle((x-219,y-22,x-126,y+22),20,color)
                c.label(x-172,y,f'{delta:+d}',24,'white',True,'mm')
            c.label(x,y,f'{v:,}',33,INK,True,'mm')
    c.draw.line((46,310,1154,310),LIGHT,2)
    for x,key,color in [(46,'ranking',GREEN),(492,'allocation',BLUE),(950,'net',INK)]:
        c.label(x,353,f"{key.title()}   {f[1][key]:+g}",29,color,True)
    c.save('contributions')

    assert w[1]['ranking']==0 and w[1]['net']==w[1]['allocation']
    c = Chart(358, 'Same rankings, different review slots',
              'Replacing scores with percentiles within each color changes how the team splits its time.')
    for i, (row, name) in enumerate([(b,'Logistic'),(w,'Percentiles')]):
        y = 183 + 83*i
        split = 238 + round(row[2]*734/n)
        c.label(46,y,name,26,INK,True)
        c.draw.rectangle((238,y-30,split,y+30),'#903654')
        c.draw.rectangle((split+3,y-30,972,y+30),'#f5d899')
        c.label((238+split)//2,y,f'{row[2]} red',24,'white',True,'mm')
        c.label((972+split)//2,y,f'{n-row[2]:,} white',24,INK,True,'mm')
        c.label(1154,y,f"{row[0]['caught']:,}",31,INK,True,'rm')
    c.label(1154,134,'Caught',20,MUTED,False,'rm')
    c.label(238,326,f"{b[2]-w[2]} slots moved from red to white. The team caught {-w[1]['net']} fewer targets.",24,INK,True)
    c.save('allocation')


if __name__ == '__main__':
    data = {}
    for line in (AUDIT/'result.log').read_text(encoding='utf8').splitlines():
        match = re.fullmatch(r'(\w+) (\{.*?\}) (\{.*?\}) (\d+)', line)
        if match:
            name, counts, effects, red = match.groups()
            data[name] = ast.literal_eval(counts), ast.literal_eval(effects), int(red)
    compare(data)
