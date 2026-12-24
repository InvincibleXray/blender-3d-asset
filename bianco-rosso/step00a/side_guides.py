"""Editable side drawing. Coordinates are nose-to-tail and height in mm.
Each pair is a corner. Six numbers describe the two handles and end of a cubic.
All of these curves are guides, never part of the vehicle body.
"""
import bpy, math
from config import *

def draw(col):
    def ink(name, rgb):
        m=bpy.data.materials.new('Guide '+name)
        c=tuple((i/255)**2.2 for i in bytes.fromhex(rgb))+(1,)
        m.diffuse_color=c
        m.use_nodes=True
        tr=m.node_tree
        tr.nodes.clear()
        em=tr.nodes.new('ShaderNodeEmission')
        em.inputs[0].default_value=c
        tr.links.new(em.outputs[0],tr.nodes.new('ShaderNodeOutputMaterial').inputs[0])
        return m
    snow=ink('Paper','F1F3F5')
    white=ink('Glint','FFFFFF')
    silver=ink('Shoulder','C6CCD3')
    mid=ink('Tangent','919BA7')
    shade=ink('Counterform','636D7A')
    carbon=ink('Recess','11161E')
    smoke=ink('Glass','222935')
    slate=ink('Cabin','353E4B')
    red=ink('Datum','E32730')
    line=ink('Seam','414C59')
    order=0
    def path(name,m,pts,pen=0):
        nonlocal order
        order+=1
        data=bpy.data.curves.new(name,'CURVE')
        data.dimensions='2D'
        data.fill_mode='BOTH'
        data.resolution_u=12
        if pen:
            data.fill_mode='NONE'
            data.bevel_depth=pen/2000
            data.bevel_resolution=2
        s=data.splines.new('BEZIER')
        s.bezier_points.add(len(pts)-1)
        def vec(x,z):return ((x-LENGTH/2)/1000,z/1000,0)
        for p,a in zip(s.bezier_points,pts):
            p.co=vec(*a[-2:])
            p.handle_left_type=p.handle_right_type='VECTOR'
        for i,a in enumerate(pts):
            if len(a)==6:
                last,p=s.bezier_points[i-1],s.bezier_points[i]
                last.handle_right_type=p.handle_left_type='FREE'
                last.handle_right=vec(*a[:2])
                p.handle_left=vec(*a[2:4])
        s.use_cyclic_u=not pen
        o=bpy.data.objects.new(name,data)
        col.objects.link(o)
        o.visible_shadow=False
        o.visible_diffuse=False
        o.visible_glossy=False
        o.rotation_euler.x=math.pi/2
        o.location.y=-WIDTH/2000-order*.00045
        o.data.materials.append(m)
        return o
    def arch(i,dr=0,reverse=False):
        x=AXLES[i];r=RADII[i]+25+dr
        delta=math.asin((RADII[i]-152)/r)
        angles=[-delta+(math.pi+2*delta)*j/52 for j in range(53)]
        if reverse:angles.reverse()
        return [(x+r*math.cos(a),RADII[i]+r*math.sin(a)) for a in angles]
    # One planar side station with negative wheel arches.
    nose=[(0,174),(79,305),(29,385),(176,526,660,807,1106,832),
          (1543,1012,1930,1165,2287,1165),(2650,1165,2800,1146,3112,1092),
          (3590,1016,3988,971,4240,930),(4323,959,4382,974,4424,965),
          (4410,895),(4340,826),(4403,741),(4494,734),(4479,514),(4520,493),
          (4490,444),(4428,419),(4310,255),(4040,158)]
    path('01 Side envelope',snow,nose+arch(1)+[(3250,151),(1390,136)]+arch(0)+[(650,130),(165,140)])
    path('02 Shoulder plane',silver,[(52,382),(184,507,715,797,1106,832),
        (1300,793),(1610,645),(2724,760),(3307,927),(2778,718),
        (1818,645),(1464,604),(1296,650),(1184,697,1068,743,866,673),(426,516)])
    path('03 Flank',silver,[(1387,216),(1390,310),(2430,403,2839,465,3281,695),
        (3194,565,3086,526,3032,383),(3127,339,3290,300,3303,291),(3310,186)])
    path('04 Sill return',mid,[(1352,179),(2565,221),(2702,234),(2846,372),
        (2906,408),(3196,268),(3309,218),(3314,164),(1389,153)])
    path('05 Rear blade',silver,[(3121,1078),(4226,919),(4408,951),(4218,824),(4108,700),
        (3928,781,3503,820,3290,741),(2955,806),(3327,923)])
    path('06 Rear bumper undercut',mid,[(4064,380),(4270,515),(4483,677),(4472,501),
        (4507,482),(4310,258),(4044,173)])
    path('07 Rear kick',carbon,[(4202,710),(4356,850),(4414,897),(4340,826),(4403,741),(4494,734)])
    path('08 Diffuser line',carbon,[(4029,155),(4048,361),(4209,388),(4325,471),
        (4485,707),(4478,514),(4520,493),(4490,444),(4414,399),(4310,251)])
    path('09 Outer lip',red,[(4187,709),(4494,734),(4486,720),(4174,699)])
    path('10 Front corner',mid,[(30,384),(244,436),(560,490),(646,490),(615,242),
        (697,143),(388,165),(263,217)])
    path('11 Intake guide',carbon,[(0,174),(78,305),(29,385),(195,440),(251,407),(419,201),(355,173)])
    path('12 Intake plane',shade,[(114,258),(228,390),(287,339),(235,245)])
    path('13 Splitter',carbon,[(0,174),(27,216),(155,153),(694,154),(735,125),(161,136)])
    path('14 Splitter datum',red,[(32,235),(135,226),(271,184),(687,162),(166,151),(126,208),(22,222)])
    path('15 Lamp guide',line,[(219,488),(250,539),(405,624,507,657,608,675),(306,512)])
    path('16 Lamp edge',white,[(233,496),(286,516),(534,642)],4)
    path('17 Front plane',white,[(384,476),(665,518),(648,488)])
    path('18 Cabin aperture',carbon,[(1214,834),(1684,1020,1937,1111,2284,1111),
        (2604,1111,2758,1091,2943,1058),(3160,1007,3244,962,3284,920),
        (3024,846,2286,775,1510,753)])
    path('19 Door glass',smoke,[(1284,835),(1706,1001,1963,1086,2268,1087),
        (2493,1087),(2575,821),(1874,768),(1514,765)])
    path('20 Quarter glass',smoke,[(2561,1081),(2790,1072),(2983,935),(2928,879),(2643,835)])
    path('21 Cabin highlight',slate,[(1476,893),(1884,1052,2027,1086,2268,1087),
        (2493,1087),(2511,1032),(2090,1033,1650,922,1476,893)])
    path('22 Buttress',line,[(2793,1082),(2965,1040),(3118,994),(3233,939),
         (3022,892),(3042,975)])
    path('23 Roof reflection',white,[(1306,882),(1782,1082,2008,1149,2290,1149),(2650,1149,2790,1130,3027,1091)],5)
    path('24 Lower aperture',carbon,[(2725,239),(2848,389),(3084,325),(3180,250),(3110,213)])
    path('25 Inlet vane',shade,[(2784,283),(2943,304),(3072,286)])
    path('26 Sill datum',red,[(1382,155),(2722,175),(3105,199),(3180,243),
        (3108,180),(2660,146),(1383,145)])
    path('27 Character line',white,[(1355,602),(2074,670),(2747,759),(3196,877)],5)
    path('28 Door sweep',line,[(1510,753),(1434,683,1445,441,1474,218),(2558,252),
         (2628,257,2650,265,2686,306),(2778,458,2848,641,2857,755),(2698,836)],3)
    for i in range(2):
        path('Arch tangent '+str(i),mid,arch(i,14)[5:-5],4)
        path('Arch highlight '+str(i),white,arch(i,21)[9:-9],5)
    # Symbolic wheel centre and five placement marks. No wheel design yet.
    for i,x in enumerate(AXLES):
        z=RADII[i]
        def at(a,r):return x+r*math.cos(a),z+r*math.sin(a)
        def circle(r):return [at(k*math.pi/48,r) for k in range(96)]
        path('Barrel tone '+str(i),carbon,circle(239))
        for j in range(5):
            a=j*2*math.pi/5
            path(f'Pitch {i}-{j}',mid,[at(a-.34,231),at(a-.085,155),at(a-.26,25),
                 at(a+.26,25),at(a+.085,155),at(a+.34,231),at(a+.29,232),
                 at(a,179),at(a-.29,232)])
        path('Centre '+str(i),silver,circle(31))
        path('Pilot '+str(i),carbon,circle(25))
        path('Axle '+str(i),red,circle(12))

