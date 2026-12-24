from shape import *
from scipy.optimize import least_squares
target=xyz(209,.5)
def project(params,x):
    az,el,d,scale,cx,cy=params
    a,b=np.radians((az,el))
    x,y,z=x-target
    delta=x*np.cos(a)-y*np.sin(a)
    k=scale/(1+(delta*np.cos(b)-z*np.sin(b))/d)
    return np.array([cx,cy])+k*np.array([x*np.sin(a)+y*np.cos(a),-delta*np.sin(b)-z*np.cos(b)])
def solve():
    marks=[((264,480,514),(49,282)),((254,553,462),(218,411)),((363,734,506),(665,320)),((590,815,620),(787,40))]
    def err(p):
        return np.concatenate([project(p,np.array(v))-t for v,t in marks])
    return least_squares(err,[14,4,1900,1.9,440,246],bounds=([-12,-10,1250,1,260,20],[45,22,8000,3,610,490])).x
if __name__=='__main__':
    p=solve()
    print(p,target)
    for i in (5,20,35,65,110,168,200,248,295,366,430,465):
        print(i,*[project(p,xyz(i,t)).round() for t in (0,.5,1)])
    for x,y in [(166,257),(248,374),(218,397),(311,391),(420,268),(449,162),(460,232),(534,300),(490,351),(568,341),(701,166),(735,78),(289,268),(580,182)]:
        dep=51 if (x,y) in [(289,268),(580,182)] else 14
        res=least_squares(lambda q:project(p,xyz(*q,dep))-[x,y],[(x-50)*.5,.5]).x
        print(x,y,res.round(3),round((xyz(*res,dep)-origin)@frame[1],2))
