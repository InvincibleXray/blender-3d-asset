"""Surface rails from the front fender and bumper control cages."""
import numpy as np
from scipy.interpolate import BSpline,CubicSpline
from config import *
origin=np.array((264.,480.,514.))
u=np.array((330.,335.,107.))
u/=np.linalg.norm(u)
n=np.cross(u,[80,-60,100])
n/=np.linalg.norm(n)
frame=np.array((u,np.cross(u,n),n))
def rail(A):
    A=np.array(A)
    t=np.linspace(1,len(A)-2,1200)
    B=BSpline(np.arange(len(A)+4)-2,A,3)(t)
    C=(B-origin)@frame.T
    return CubicSpline(C[:,0],C[:,1:])
lo=rail([(260,460,515),(264,463,515),(261,478,512),(254,498,499),(250,542,465),(254,556,461),
         (279,598,472),(339,695,496),(358,725,504),(364,735,506),(376,740,513),(430,761,541),
         (477,780,565),(519,797,586),(557,807,604),(590,817,618),(616,835,620)])
hi=rail([(246,448,506),(268,481,516),(290,514,526),(344,589,546),(426,680,574),(510,756,599),
         (595,815,623),(678,871,628)])
def xyz(a,t,depth=0):
    h,k=hi(a)
    b,m=lo(a)
    return origin+np.array([a,h+(b-h)*t,k+(m-k)*t-6*t*(1-t)+depth])@frame
def at(a,d,depth=0):
    return xyz(a,(d-hi(a)[0])/(lo(a)[0]-hi(a)[0]),depth)
