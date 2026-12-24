"""Pair fitted cameras with unmodified crops from the press images."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
root=Path(__file__).resolve().parent
out=root/'renders'
def camera(tag,num,x,y,w,h):
    im=Image.open(out/(tag+'.png')).convert('RGB')
    assert im.size==(w,h)
    ref=Image.open(root.parent/'step00b'/f'reference/ev{num}.jpg').convert('RGB').crop((x,y,x+w,y+h))
    return im,ref
shots={'angle':camera('angle',18,174,362,804,482),
       'front':camera('front',16,448,451,720,424),
       'plan':camera('plan',13,154,240,510,600)}
def sheet(label,width,rows):
    ht=54+sum(round(width*box[3]/box[2])+48 for _,_,box in rows)
    board=Image.new('RGB',(width*2+3,ht),'#141920')
    d=ImageDraw.Draw(board)
    y=0
    f=ImageFont.truetype('arialbd.ttf',17)
    small=ImageFont.truetype('arial.ttf',15)
    for shot,section,(a,b,w,h) in rows:
        dy=round(width*h/w)
        for j,pic in enumerate(shots[shot]):
            x=j*(width+3)
            d.rectangle((x+18,y+16,x+20,y+32),fill='#EE4A3E')
            d.text((x+33,y+24),'00C    /    FRONT BUMPER' if not j else 'HURAC\u00c1N EVO    /    PRESS',font=f,fill='white',anchor='lm')
            d.text((x+width-20,y+25),section,font=small,fill='#C7D0DD',anchor='rm')
            box=(a,b,a+w,b+h)
            assert a+w<=pic.width and b+h<=pic.height
            board.paste(pic.resize((width,dy),Image.Resampling.LANCZOS,box=box),(x,y+48))
        y+=dy+48
    d.text((18,y+25),'Scope    /    Bumper, intakes and splitter.   Empty headlamp openings.',fill='#E9EEF2',anchor='lm',font=small)
    d.text((width*2-18,y+25),'Reference    /    Automobili Lamborghini via Zero2Turbo, 2019',fill='#C7D0DD',anchor='rm',font=small)
    board.save(out/('l00c_'+label+'.png'))
sheet('vs_ref',700,[('angle','THREE-QUARTER',(0,0,804,482)),('front','FRONT',(0,0,720,424))])
sheet('crops_vs_ref',580,[('front','CENTRE INLET',(110,201,500,222)),('angle','CORNER DUCT',(148,246,362,230)),('angle','WHEEL ARCH RETURN',(410,155,287,300))])
