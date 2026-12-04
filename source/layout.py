"""Re-typeset the 3 December edition using Pillow and the supplied Claude artwork."""
import json, math, sys, zlib
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from main import write_entry

stories = json.loads((HERE/'stories.json').read_text())
countries = json.loads((HERE/'world.json').read_text())['features']
old = Image.open(HERE/'claude-v3.png').convert('RGB')
navy, paper, red, gold = '#101e30', '#fffdf7', '#a32b22', '#ffca45'
muted, rule, green = '#414f5a', '#cac5b6', '#126151'
page = Image.new('RGB',(1024,1024),paper)
d = ImageDraw.Draw(page)
@lru_cache(maxsize=256)
def face(size,weight=700):
    f=ImageFont.truetype(str(HERE/'type/archivo/font.ttf'),size)
    f.set_variation_by_axes([weight])
    return f

def txt(x,y,s,size,color=navy,weight=700,w=None):
    while w and d.textlength(s,font=face(size,weight))>w:
        size-=1
    d.text((x,y),s,fill=color,font=face(size,weight),anchor='lt')
    return size

def box(x,y,w,h,c):
    d.rectangle((x,y,x+w-1,y+h-1),fill=c)

def badge(x,y,status):
    colors={'CONFIRMED':green,'OFFICIAL':'#254e78','REPORTED':'#825015'}
    w=math.ceil(d.textlength(status,font=face(11)))+10
    box(x-w,y,w,16,colors[status])
    txt(x-w+5,y+3,status,11,'white')

def number(x,y,n,rad=12):
    d.ellipse((x-rad,y-rad,x+rad,y+rad),fill=navy,outline=paper,width=1)
    d.text((x,y),str(n),font=face(rad+2),fill='white',anchor='mm',stroke_width=0)

def polygons():
    for feat in countries:
        g=feat['geometry']
        for poly in (g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]):
            yield poly[0]

def landmap(w,h,west,east,south,north,water,land,center180=False):
    im=Image.new('RGB',(w,h),water); pen=ImageDraw.Draw(im)
    def coord(lon,lat):
        return ((lon-west)*w/(east-west),(north-lat)*h/(north-south))
    for ring in polygons():
        for shift in ([0,360] if center180 else [0]):
            pts=[coord(lon+shift,lat) for lon,lat in ring]
            if max(p[0] for p in pts)>=0 and min(p[0] for p in pts)<w:pen.polygon(pts,fill=land)
    return im,coord

crops={'kyiv':(7,177,338,283),'nvidia':(347,177,675,283),
       'riyadh':(10,453,203,500),'eu':(212,452,407,500),'papua':(415,452,610,500),
       'nepal':(621,452,813,500),'india':(416,623,611,670),'space':(622,622,813,670),
       'korea':(8,623,202,670),'flights':(824,622,1014,670)}
def illustration(kind,w,h):
    if kind in crops:
        art=old.crop(crops[kind])
        if kind in ('kyiv','nvidia'):
            clean=ImageDraw.Draw(art)
            clean.rectangle((0,0,107 if kind=='kyiv' else 123,20),fill=art.getpixel((1,22)))
            return art.resize((w,h),Image.Resampling.LANCZOS)
        return ImageOps.fit(art,(w,h),method=Image.Resampling.LANCZOS)
    if kind=='enso':
        im,projection=landmap(w,h,100,294,-40,48,'#244e67','#99b0a7',True)
        p=ImageDraw.Draw(im)
        for height,color,lims in [(9,'#d4683e',(166,276)),(5,'#f4a044',(180,270)),(2.6,'#ffe49a',(196,261))]:
            top=[];bottom=[]
            for i in range(101):
                t=i/100;lon=lims[0]+(lims[1]-lims[0])*t
                x,y=projection(lon,1.5*math.sin(t*5))
                width=height*math.sin(math.pi*t)**0.70
                top.append((x,y-width));bottom.append((x,y+width))
            p.polygon(top+bottom[::-1],fill=color)
        p.text((w-8,h-6),'EQUATORIAL PACIFIC',font=face(13),fill='white',anchor='rs')
        return im
    if kind=='nasa':
        im=Image.new('RGB',(w,h),'#152a40'); p=ImageDraw.Draw(im)
        p.ellipse((-10,h//2,132,180),fill='#42829b',outline='#b7ded3',width=3)
        p.arc((-45,12,238,103),189,323,fill='#e4bc62',width=2)
        p.line((74,33,166,19),fill='#c7dbe5',width=3)
        for x,y in [(80,25),(126,18)]:
            p.polygon([(x,y+3),(x+31,y-2),(x+31,y+9),(x,y+14)],fill='#729ec0',outline='#d8e8f1')
        p.polygon([(113,22),(124,19),(129,27),(116,31)],fill=gold)
        return im
    im=Image.new('RGB',(w,h),'#a9cbd0');p=ImageDraw.Draw(im)
    p.polygon([(0,0),(40,0),(14,20),(0,28)],fill='#688f85')
    p.ellipse((w-44,h-13,w-31,h-7),fill='#688f85')
    cx,cy=w//2,h//2
    p.polygon([(cx,cy-21),(cx+3,cy-5),(cx+43,cy+4),(cx+43,cy+7),(cx+4,cy+3),(cx+4,cy+13),(cx+14,cy+17),(cx+13,cy+19),(cx,cy+16),(cx-13,cy+19),(cx-14,cy+17),(cx-4,cy+13),(cx-4,cy+3),(cx-43,cy+7),(cx-43,cy+4),(cx-3,cy-5)],fill=navy)
    return im

box(0,0,1024,82,navy)
txt(15,10,'THURSDAY',21,gold)
txt(14,34,'WORLD NEWS',26,paper)
txt(174,7,'3 DECEMBER 2026',77,paper,w=665)
box(859,17,2,49,gold)
txt(877,18,'13 DRAWN STORIES',16,gold)
txt(877,42,'16 NEWS BRIEFS',16,paper)
for i,(stat,detail) in enumerate([('At least 4','killed at Kyiv’s Oasis mall'),('+3.6°C','Pacific warming forecast¹'),('3,915','flood missing declared dead'),('20:14 UTC','Clipper passes Earth')]):
    x=13+i*251
    if i:box(x-7,89,1,32,rule)
    txt(x,88,stat,25,red)
    txt(x,115,detail,15,muted)
box(0,137,1024,2,navy)
leads=stories['lead']
for i,(lab,lines,context,impact,source,status,art,_,urls) in enumerate(leads):
    x=12+i*336;w=328
    page.paste(illustration(art,w,83),(x,149))
    number(x+17,165,i+1)
    txt(x,241,lab,16,red)
    for j,line in enumerate(lines):txt(x,264+32*j,line,34,navy,w=w-1)
    txt(x,334,context,17,muted,500,w=w)
    txt(x,357,'WHY IT MATTERS',13,red)
    # Two short lines of impact copy keep the source footer clear.
    fields=[['Civilians faced a third straight day of attacks.'],
            ['US export controls failed to keep every','restricted chip out of China.'],
            ['49m more people could face acute food','insecurity by the end of 2027.']][i]
    for j,line in enumerate(fields):txt(x,374+16*j,line,17,navy,550,w=w-1)
    txt(x,414,source,14,muted,w=w-95);badge(x+w,411,status)
box(12,435,1000,2,navy)

for i,(loc,lines,consequence,source,status,art,_,urls) in enumerate(stories['scenes']):
    col,row=i%5,i//5;x=12+col*201;y=446+row*137;w=195
    page.paste(illustration(art,w,47),(x,y))
    number(x+13,y+13,i+4,10)
    txt(x,y+52,loc,13,red)
    for j,line in enumerate(lines):txt(x,y+69+21*j,line,23,navy,w=w)
    txt(x,y+113,consequence,14,muted,500,w=w)
    # Put source and evidence class on the art plate, with a solid backing.
    labelw=math.ceil(d.textlength(source,font=face(11)))+8
    box(x+w-labelw,y+31,labelw,16,paper);txt(x+w-labelw+4,y+34,source,11,navy)
    badge(x+w,y,status)
    if row==0:box(x,y+132,w,1,rule)

bottom=722
box(12,bottom,332,25,navy);txt(18,bottom+5,'THE DAY ON THE MAP',16,'white')
box(352,bottom,660,25,navy);txt(359,bottom+5,'16 MORE DEVELOPMENTS',16,'white')
world,proj=landmap(332,173,-180,180,-59,80,'#dfebec','#babda9')
page.paste(world,(12,752))
# Mark exact locations with dots; offset circles keep neighbouring stories distinct.
offset={1:(15,-13),2:(-2,-5),3:(0,0),4:(8,-20),5:(-4,20),
        6:(-12,11),7:(3,10),8:(10,9),9:(-2,20),10:(-12,-12),
        11:(11,-17),12:(16,2),13:(-16,-2)}
pins=[]
for i,story in enumerate(leads+stories['scenes'],1):
    lon,lat=story[-2];xx,yy=proj(lon,lat);x,y=12+xx,752+yy
    dx,dy=offset[i];mx,my=x+dx,y+dy
    d.line((x,y,mx,my),fill=red,width=1)
    d.ellipse((x-1,y-1,x+1,y+1),fill=red)
    pins.append((mx,my,i))
for mx,my,i in pins:number(mx,my,i,8)
txt(14,933,'Numbers match the illustrated stories above.',15,muted,500,w=325)
txt(14,956,'3  Equatorial Pacific   •   6  Atlantic flyby',15,navy,w=325)
for i,(loc,headline,source,*urls) in enumerate(stories['briefs']):
    col,row=i//8,i%8;x=357+col*331;y=752+row*29
    txt(x,y,loc,12,red,w=138)
    txt(x+139,y,source,11,muted,500,w=182)
    txt(x,y+13,headline,16,navy,650,w=320)
    box(x,y+27,321,1,rule)
box(12,989,1000,1,navy)
txt(12,998,'CONFIRMED  2+ newsrooms',14,green)
txt(201,998,'OFFICIAL  primary source',14,'#254e78')
txt(385,998,'REPORTED  attributed report',14,'#825015')
txt(604,998,'¹ Forecast mean sea-surface anomaly, Dec 2026–Feb 2027.',14,muted,500,w=407)

# Each horizontal print section is packed separately for the offline contest entry.
indexed=page.quantize(256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
assets=ROOT/'assets';assets.mkdir(exist_ok=True)
(assets/'palette.rgb').write_bytes(bytes(indexed.getpalette()))
layout={'size':[1024,1024],'paper':0,'layers':[]}
for name,lo,hi in [('date',0,143),('leads',143,441),('scenes',441,722),('index',722,1024)]:
    file=name+'.z';(assets/file).write_bytes(zlib.compress(indexed.crop((0,lo,1024,hi)).tobytes(),9))
    layout['layers'].append({'file':file,'box':[0,lo,1024,hi-lo]})
(assets/'layout.json').write_text(json.dumps(layout,indent=2)+'\n')
write_entry(ROOT/'entry.png')
