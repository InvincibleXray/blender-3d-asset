"""Cubic rail lofts around the 00B front shut line. X starts at the nose."""
from config import *
from math import radians,sin,cos
def mix(p,q,k):
    return tuple(x+(y-x)*k for x,y in zip(p,q))
def curve(p,a,b,q,t):
    x,y,z=mix(p,a,t),mix(a,b,t),mix(b,q,t)
    return mix(mix(x,y,t),mix(y,z,t),t)
def mirror(row):return [(x,-y,z) for x,y,z in row]
def both(half):return [mirror(r) for r in half[:0:-1]]+half
def smooth(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)

def shell():
    # Build a continuous cross-car skin, leaving a distinct pocket for each lamp.
    R=[]
    T=[0,.062,.17,.36,.53,.68,.78,.875,.952,1.]
    def draw(p,a,b,q):
        R.append([curve(p,a,b,q,t) for t in T])
    for y in [0,47,67,76,117,126,146,202,278,351,392,407,414,418,422,432,434.015,438.82,446.88,454.94,460.21,463]:
        x=169+99*(y/463)**1.7+39*(1-smooth((y-67)/59))
        z=374+.59*x-.00016*x*x-5*(y/600)**2-.096*max(y-430,0)*(x/1087)**1.15
        p=(x-PANEL_GAP,y,z-2.45)
        u=y/463
        q=(21+28*u*u,311*u,323+11*u*u)
        # Let the small central notch disappear into the low leading surface.
        a=(112+78*u*u,y*.89,441+29*u*u)
        b=(47+44*u*u,y*.755,382+21*u*u)
        # A narrow change in tangent runs from the lamp to the centre inlet.
        # Preserve a gentle arc across the centre and sharpen the two corners.
        w=u**2.95
        a=(a[0],a[1],a[2]-18*w)
        b=(b[0],b[1],b[2]-16*w)
        draw(p,a,b,q)
    draw((261,478,512),(184,427,452),(90,359,390),(54,322,337))
    draw((254,498,499),(179,457,445),(96,386,389),(62,350,342))
    draw((250,542,465),(177,515,421),(108,461,389),(74,400,351))
    draw((254,556,461),(187,533,421),(121,478,390),(84,430,357))
    # The flat, triangular cheek leads into the sharp break below the lamp.
    draw((279,598,472),(215,583,439),(158,541,404),(117,502,369))
    draw((339,695,496),(293,696,467),(243,674,432),(196,665,399))
    draw((358,725,504),(316,729,475),(274,726,444),(228,724,409))
    draw((364,735,506),(325,740,479),(284,745,447),(242,749,412))
    draw((376,740,513),(338,749,485),(298,755,450),(255,759,413))
    draw((430,761,541),(396,782,504),(345,787,452),(282,784,410))
    draw((477,780,565),(461,816,508),(396,829,434),(311,801,396))
    draw((519,797,586),(501,845,503),(431,862,414),(349,822,360))
    draw((557,807,604),(553,873,512),(475,892,390),(399,845,294))
    draw((590,817,618),(593,891,512),(536,912,367),(449,860,231))
    draw((616,835,620),(621,903,516),(549,915,353),(471,866,200))
    draw((644,851,621),(639,914,513),(572,922,346),(496,877,184))
    draw((678,871,623),(673,930,498),(593,931,334),(533,893,175))
    # The last span blends into the circular wheel-arch return.
    outer=[]
    for t in T:
        a=radians(118.7+90.6*t)
        outer.append((WHEEL_X+ARCH*cos(a),956-20*t*t,TYRE+ARCH*sin(a)))
    start=R[-1]
    for w,y,z in [(.38,904,625),(.62,928,629),(.83,944,632),(.925,952,634),(1.,956,636)]:
        row=[]
        for j,(a,b) in enumerate(zip(start,outer)):
            x,yy,h=mix(a,b,w)
            row.append((x,yy+(y-(871+85*w))*(1-T[j])**2+9*w*(1-w)*4*T[j], h+(z-636)*.11*(1-T[j]) if w!=1 else h))
        R.append(row)
    return both(R)

def strip(points,coords):
    return [[(x+dx,y+dy,z+dz) for dx,dy,dz in coords] for x,y,z in points]

def surfaces():
    S={}
    cap=shell()
    S['Bumper']=cap
    half=cap[len(cap)//2:]
    edge=[r[-1] for r in half]
    # Sculpt the underside of the upper lip and the inside of each intake.
    throat=[]
    for i,(x,y,z) in enumerate(edge):
        roll=smooth((i-29)/7)
        depth=185-50*roll
        q=(x+.9,y-.75*roll,z-1.25)
        throat.append([q,(x+8,y-3*roll,z-6+5*roll),
                       (x+27,y-10*roll,z-15+14*roll),
                       (x+depth*.52,y-20*roll,z-25+28*roll),
                       (x+depth,y-40*roll,z-37+37*roll)])
        if i==36:break
    S['Airway']=both(throat)
    # Two-level splitter extending to the leading side of the arch.
    lip=[(4,0,115),(4,86,115),(8,200,115),(18,301,115),(44,422,115),
         (58,479,115),(68,501,116),(113,586,122),(177,689,132),
         (209,758,140),(215,769,141),(264,804,142),(359,850,143),
         (464,888,143),(568,912,143),(682,931,143),(731,935,143)]
    deck=[]
    for x,y,z in lip:
        f=smooth((y-475)/460)
        depth=555-.75*(x-4)
        deck.append([(x,y,z),(x+7*(1-f),y-6*f,z+.7),
            (x+24*(1-f),y-26*f,z+2),(x+depth*.34,y-87*f,z+3),
            (x+depth*.78,y-114*f,z+4),(x+depth,y-140*f,z+4)])
    S['Splitter']=both(deck)
    S['Accent']=both(strip(lip,[(0,0,1),(0,0,-4),(2,0,-7)]))
    # Rising centre bridge, with folded feet against the splitter.
    bridge=[(55,0,246),(54,120,247),(54,231,250),(54,260,251),
            (54,279,248),(54,300,234),(56,364,191),(67,454,132),(70,470,124),(75,482,119)]
    S['Bridge']=both(strip(bridge,[(0,0,0),(5,0,0),(32,0,-1),(130,0,1),(209,0,3)]))
    S['CentreDuct']=both(strip([(76,0,119),(78,232,119),(93,315,120),(117,386,123),(145,406,125)],
                              [(0,0,0),(6,0,1),(65,0,6),(230,0,13)]))
    # Horizontal aerofoil and central upright deep in the lower inlet.
    rib=[(104,0,175),(104,78,175),(107,235,176),(112,314,178),(116,364,179),(119,381,181)]
    S['Fin']=both(strip(rib,[(0,0,0),(5,0,2),(14,0,3),(56,0,2),(88,0,0)]))
    spine=[(106,0,125),(104,0,130),(101,0,174),(94,0,225),(92,0,244)]
    S['Spine']=strip(spine,[(0,0,0),(6,0,0),(35,0,0),(85,0,0)])
    # Light silver planes folded into each corner opening.
    wing=[(77,382,197),(78,399,193),(85,432,188),(97,463,188),(165,655,201),
          (177,673,203),(181,684,201),(199,714,187),(229,764,163),
          (248,785,158),(302,817,159),(385,841,171),(454,862,194),(473,866,202)]
    flaps=[]
    for i,(x,y,z) in enumerate(wing):
        k=smooth((i-8)/5)
        flaps.append([(x,y,z),(x+6,y-1*k,z+1.2),(x+40,y-14*k,z+4),
           (x+101,y-35*k,z+9),(x+166-41*k,y-87*k,z+12)])
    # Tapered vertical vanes and recessed ramps.
    vane=[]
    for h in (0,.04,.22,.66,.96,1):
        base=mix((192,674,202),(267,742,408),h)
        vane.append([tuple(c+d for c,d in zip(base,v)) for v in
            [(0,0,0),(4,2,0),(25,5,2-2*h),(82,8,6-11*h),(183,2,9-32*h)]])
    ramp=[]
    for x,y,z in wing[:10]:
        u=(y-382)/403
        ramp.append([(x,y,z-4),(x+19,y,z-19),(x+50,y,134+20*u),(x+82,y,120+24*u)])
    # Backing for the curved cellular grille and side ducts.
    screen=[]
    for y in [0,95,200,325,432,546,621,694,740,783,816]:
        x=226+.000463*y*y
        screen.append([(x,y,116),(x,y,149),(x,y,280),(x,y,399),(x,y,430)])
    S['Screen']=both(screen)
    # Black inner returns on the two empty headlight recesses, no optical parts.
    bucket=[]
    low=[(262,475,509),(252,506,489),(253,551,462),(276,594,470),
         (326,677,492),(364,735,506),(410,753,530),(470,777,561),(550,804,602),(590,817,618)]
    high=[(268,481,516),(289,512,526),(314,550,535),(342,587,545),
          (422,676,572),(484,733,592),(510,756,599),(542,778,609),(575,802,618),(595,815,623)]
    for bot,top,j in zip(low,high,[22,23,24,26,27,29,31,32,34,35]):
        x,y,z=bot
        a,b,c=top
        end=(a+6,b-4,c-6)
        start=(x+17,y-3,min(z-18,c-57))
        u,v,w=half[j][2]
        flange=(u+4.5,v-2.4,w-1.2)
        bucket.append([flange,mix(flange,start,.24),start,tuple(v+d for v,d in zip(mix(start,end,.28),(33,-13,0))),
                       tuple(v+d for v,d in zip(mix(start,end,.76),(29,-9,0))),end])
    S['Pocket_R']=bucket
    S['Pocket_L']=[mirror(r) for r in bucket]
    # A pair of dark inner duct walls hides the cellular panel's cutoff.
    wall=[]
    for h in [0,.05,.38,.85,1]:
        x,y,z=mix((315,749,148),(330,792,401),h)
        wall.append([(x,y,z),(x+43,y+16,z),(x+119,y+54,z),(x+211,y+82,z)])
    # Recessed edge of the corner opening and its junction with the centre bridge.
    channel=[]
    for x,y,z in [(101,386,195),(118,399,220),(153,419,263),(164,427,320),(164,428,345)]:
        channel.append([(x,y,z),(x+16,y-2,z),(x+127,y-6,z),(x+235,y+29,z)])
    S['Channel_R']=channel
    S['Channel_L']=[mirror(r) for r in channel]
    S['Liner_R']=wall
    S['Liner_L']=[mirror(r) for r in wall]
    for k,rows in [('Wing',flaps),('Vane',vane),('Ramp',ramp)]:
        S[k+'_R']=rows
        S[k+'_L']=[mirror(r) for r in rows]
    return S
def sculta():
    lines=['units("mm")']
    for tag,rows in surfaces().items():
        grid=[[(round(x-MID,5),round(y,5),round(z,5)) for x,y,z in row] for row in rows]
        lines.append(f'{tag} = sheet({grid},t={SKIN})')
    return '\n'.join(lines)+'\n'

