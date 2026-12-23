"""SEV XV. Source/exposure timeline in 24 fps frames."""
import math
points=[(1,1),(43,60),(76,94),(109,135),(139,177),(162,210),(194,257),(226,311),(270,373),(299,411),(329,452),(379,516),(408,552)]
def source(k,n):
 if k=='B':return 1+(n-1)*119/95
 t=points
 d=[(b[1]-a[1])/(b[0]-a[0]) for a,b in zip(t,t[1:])]
 if n<=1:return 1+(n-1)*d[0]
 if n>=408:return 552+(n-408)*d[-1]
 slopes=[d[0]]+[2*a*b/(a+b) for a,b in zip(d,d[1:])]+[d[-1]]
 i=next(i for i in range(len(t)-1) if n<=t[i+1][0])
 x,y=t[i];x1,y1=t[i+1];u=(n-x)/(x1-x)
 return y+(y1-y)*u*u*(3-2*u)+(x1-x)*u*(1-u)*((1-u)*slopes[i]-u*slopes[i+1])
from functools import lru_cache
@lru_cache(None)
def screen(k,f):
 if k=='B':return 1+(f-1)*95/119
 a,b=-1000.,2000.
 for _ in range(29):
  m=(a+b)/2
  if source(k,m)<f:a=m
  else:b=m
 return (a+b)/2
def shutter(k,n):
 if k=='B':return .56+.061*math.exp(-((n-13)*.17)**2)
 return .46-.208*math.exp(-((n-43.)/5.6)**2)-.056*math.exp(-((n-108.)/18.)**2)+.055*math.exp(-((n-205.)/66.)**2)-.046*math.exp(-((n-317.)/26.)**2)
