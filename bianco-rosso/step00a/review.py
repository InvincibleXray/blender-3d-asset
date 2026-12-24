"""Dimension sheet and photo comparisons, from the same saved Blender side camera."""
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
from config import *
out=Path(__file__).resolve().parent/'renders'
side=Image.open(out/'side.png').convert('RGB')
ref=Image.open(out.parent/'reference/press.jpg').convert('RGB')
white='#F5F6F9'
red='#FF5756'
mist='#AFBDCE'
bg='#171B21'
def font(s,b=False):return ImageFont.truetype('arialbd.ttf' if b else 'arial.ttf',s)
def label(x,y,msg,size,color=white,bold=False,anchor='lm'):
    d.text((x,y),msg,fill=color,font=font(size,bold),anchor=anchor)
def tag(x,y,msg):
    d.rectangle((x,y-11,x+4,y+11),fill=red)
    label(x+17,y,msg,19,white,True)
def dim(a,b,y,msg):
    for x in [a,b]:
        d.line((x,y-7,x,y+7),fill=mist,width=2)
    mid=(a+b)/2
    gap=font(23,True).getlength(msg)/2+16
    for start,end in [(a,mid-gap),(mid+gap,b)]:
        d.line((start,y,end,y),fill=mist,width=1)
    label(mid,y,msg,23,white,True,'mm')
board=Image.new('RGB',(1680,802),bg)
board.paste(side,(0,78))
d=ImageDraw.Draw(board)
tag(48,39,'00A     /     HURAC\u00c1N EVO     /     AWD COUP\u00c9')
label(1632,39,'3D TYRES + RIM GAUGES     /     2D SIDE STUDY',19,mist,True,'rm')
P=side.width/SIDE_SPAN/1000
x=lambda mm:840+(mm-LENGTH/2)*P
z=lambda mm:413+(560-mm)*P
dim(x(0),x(LENGTH),151,f'{LENGTH:,} mm')
for mm,h in [(0,174),(LENGTH,493)]:
    d.line((x(mm),165,x(mm),z(h)-13),fill='#677381')
    d.line((x(mm),z(h)+16,x(mm),653),fill='#677381')
for mm,r in zip(AXLES,RADII):
    for a in range(round(z(r)+16),651,11):d.line((x(mm),a,x(mm),a+5),fill='#A0ABB9')
    d.line((x(mm)-8,z(0)+2,x(mm)+8,z(0)+2),fill=red,width=3)
dim(x(0),x(AXLES[0]),663,f'~{FRONT_OVERHANG:,}')
dim(x(AXLES[0]),x(AXLES[1]),663,f'{WHEELBASE:,} mm  /  WHEELBASE')
dim(x(AXLES[1]),x(LENGTH),663,f'~{REAR_OVERHANG:,}')
label(840,713,'Overhangs estimated in mm     /     Nominal tyre sizes shown without load',19,mist,False,'mm')
for ax,ty,pos in zip(('FRONT','REAR'),TYRES,(48,900)):
    label(pos,775,ax,18,red,True)
    label(pos+90,775,f'{ty[0]}/{ty[1]} R{ty[2]}     /     {TRACKS[int(ax=="REAR")]:,} mm track',19,white,True)
board.save(out/'00a.png')
def proof(name,rows,w,h):
    global d
    sheet=Image.new('RGB',(2*w+2,(h+54)*len(rows)+40),bg)
    d=ImageDraw.Draw(sheet)
    for i,(title,a,b) in enumerate(rows):
        for c,(src,box) in enumerate([(side,a),(ref,b)]):
            y=(54+h)*i
            l=c*(w+2)
            tag(l+19,y+27,('00A    /    ' if not c else 'PHOTO    /    ')+title)
            cx,cy,span=box
            hh=span*h/w*.5
            piece=src.resize((w,h),Image.Resampling.LANCZOS,box=(cx-span/2,cy-hh,cx+span/2,cy+hh))
            sheet.paste(piece,(l,y+54))
    label(18,sheet.height-20,'Orthographic study     /     Press photograph in perspective     /     Automobili Lamborghini via Zero2Turbo, 2019',15,mist)
    sheet.save(out/name)
proof('l00a_vs_ref.png',[('SIDE PROFILE',(840,332,1650),(805,605,1460))],760,290)
proof('l00a_crops_vs_ref.png',[('NOSE + FRONT AXLE',(369,370,650),(395,649,572)),
 ('ROOF + GLASSHOUSE',(831,226,808),(803,509,709)),
 ('REAR ARCH + OVERHANG',(1337,361,623),(1246,630,554))],615,325)

