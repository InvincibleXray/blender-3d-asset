"""Stations for three compound-curved skins. X from splitter, +Y to the right."""
from config import *
from math import cos,sin,radians

def mix(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))

def smooth(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)

def rail(x):
    t=(x-268)/819
    return 463+316*(1.60*t-.60*t*t)

def height(x,y):
    return 374+.59*x-.00016*x*x-5*(y/600)**2-.096*max(y-430,0)*(x/1087)**1.15

# Inboard longitudinal stations are common to the fenders and bonnet.
X=[268,290,344,426,510,595,678,756,829,887,942,993,1040,1087]

def bonnet():
    rows=[]
    for xa in X:
        t=(xa-268)/819
        # Outer width opens towards the windscreen while the ridges converge.
        ridge=418-78*t
        w=rail(xa)
        fade=smooth((t-.045)/.114)*smooth((.956-t)/.135)
        half=[]
        for a,b,lift in [(0,0,0),(47,39,0),(67,56,0),(76,64,0),(117,99,0),
                         (126,106,0),(146,123,0),(202,168,0),(278,226,0),
                         (351,283,.01),(392,312,.14),(407,329,.58),
                         (414,336,.91),(418,340,1.0),(422,344,.52),(432,354,.08)]:
            y=a+(b-a)*t
            lead=169+99*(a/463)**1.7+39*(1-smooth((a-67)/59))
            tail=868+219*(b/779)**2.5
            x=lead*(1-t)+tail*t
            # Dissipate the central notch toward the middle of the panel.
            x-=39*(1-smooth((a-67)/59))*(1-t)*smooth(t/.52)
            half.append((x,y,height(x,y)+lift*RIDGE_RISE*fade))
        for f in (.065,.22,.48,.74,.91,1.):
            a=432+31*f
            b=354+425*f
            y=ridge+14+(w-ridge-14)*f
            x=(169+99*(a/463)**1.7)*(1-t)+(868+219*(b/779)**2.5)*t
            half.append((x,y,height(x,y)))
        rows.append([(x,-y,z) for x,y,z in half[:0:-1]]+half)
    return rows

def fender():
    # Each transverse section goes from the shut line to the wheel opening.
    # Tangents at either end control shoulder light and arch flare separately.
    rows=[]
    def section(p,a,b,edge,lip):
        row=[]
        for t in (0,.095,.235,.40,.56,.71,.84,.94,1.):
            pa,ab,be=mix(p,a,t),mix(a,b,t),mix(b,edge,t)
            row.append(mix(mix(pa,ab,t),mix(ab,be,t),t))
        # Hold the broad shoulder taut and change tangent at its outboard break.
        # The crease fades into both the headlamp edge and the door return.
        w=smooth((p[0]-430)/335)*smooth((1480-p[0])/220)
        j=5
        ridge=tuple(q+v*w for q,v in zip(row[j],(0,2.7,3.7)))
        row=[mix(pt,mix(p,ridge,t/.71) if t<=.71 else mix(ridge,edge,(t-.71)/.29),
                 w*.27) for pt,t in zip(row,(0,.095,.235,.40,.56,.71,.84,.94,1.))]
        row[5:6]=[mix(row[4],ridge,.79),ridge,mix(ridge,row[6],.28)]
        row.extend(mix(edge,lip,t) for t in (.17,.72,1.))
        rows.append(row)
    def inn(x):
        return (x,rail(x)+GAP,height(x,rail(x))+.2)
    for x,y,z,rise,drop in [
        (268,481,516,1,.6),(290,514,526,3,3),(344,589,546,6,7),
        (426,680,574,10,13),(510,756,599,15,19),(595,815,623,18,26),
        (678,871,628,19,30),(756,920,632,20,35)]:
        p=inn(x)
        width=y-p[1]
        q=(x,y,z)
        a=(x,p[1]+.46*width,p[2]+rise)
        b=(x,y-.29*width,z+drop)
        e=mix(q,p,.15-.05*smooth((x-595)/161))
        e=(e[0],e[1],z+(.4-.10*smooth((x-595)/161))*drop)
        section(p,a,b,e,q)
    # The opening runs from the bumper junction to the lower door return.
    # angle from rearward horizontal, inner edge, shoulder controls, outer Y
    for angle,p,a,b,oy in [
        (117.5,inn(829),(829,825,758),(840,922,708),957),
        (112,inn(887),(893,845,777),(891,930,728),961),
        (106,inn(942),(945,861,799),(938,932,750),964),
        (98,inn(993),(996,865,809),(989,934,762),965),
        (90,inn(1040),(1040,867,817),(1040,936,771),966),
        (82,inn(1087),(1094,868,822),(1096,939,775),966),
        (74,(1128,792,797),(1149,868,823),(1152,942,771),965),
        (64,(1206,803,794),(1226,878,815),(1221,940,748),962),
        (55,(1292,818,782),(1321,885,799),(1292,938,718),958),
        (44,(1390,842,755),(1406,902,769),(1369,941,669),955),
        (33,(1474,866,732),(1464,910,727),(1434,939,615),952),
        (24,(1460,898,684),(1457,935,646),(1436,940,565),951),
        (14,(1450,923,586),(1445,938,547),(1427,942,487),950),
        (5,(1446,932,485),(1444,937,448),(1426,939,411),949),
        (-5,(1448,929,393),(1447,933,360),(1428,935,332),947),
        (-15,(1456,919,286),(1450,925,271),(1417,933,255),944),
        (-24,(1464,911,218),(1445,914,210),(1401,929,203),938),
        (-30,(1474,902,154),(1448,908,154),(1392,921,152),932)]:
        u=radians(angle)
        lip=(WHEEL_X+ARCH*cos(u),oy,PREV['RADII'][0]+ARCH*sin(u))
        dr=22 if angle<=116 else 15
        edge=(lip[0]+dr*cos(u),oy-2.25,lip[2]+dr*sin(u) if angle>=-22 else lip[2]+(angle+30)*dr*sin(u)/8)
        section(p,a,b,edge,lip)
    return rows

def grids():
    right=fender()
    return {'Bonnet':bonnet(),'Fender_R':right,'Fender_L':[[ (x,-y,z) for x,y,z in row] for row in right]}

def sculta():
    lines=['units("mm")']
    for name,rows in grids().items():
        grid=[[(round(x-MID,5),round(y,5),round(z,5)) for x,y,z in row] for row in rows]
        lines.append(f'{name} = sheet({grid},t={PANEL_THICKNESS})')
    return '\n'.join(lines)+'\n'

