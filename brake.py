"""SEV 03. Travel in metres. n is the A-plate number at 24 fps."""
import math
START=188
END=274
HOLD=1796.
FPS=24
duration=(END-START)/FPS
c0=1553.310302734375
c1=142.19384765625*duration
c2=-24.6796875*duration**2*.5
d=HOLD-c0
c3=10*d-6*c1-3*c2
c4=-15*d+8*c1+3*c2
c5=6*d-3*c1-c2
def height(n):
 if n>=END:return HOLD
 u=(n-START)/(END-START)
 return c0+u*(c1+u*(c2+u*(c3+u*(c4+u*c5))))
def speed(n):
 if n>=END:return 0.
 u=(n-START)/(END-START)
 return (c1+u*(2*c2+u*(3*c3+u*(4*c4+5*c5*u))))/duration
def ramp(t):
 t=max(0.,min(1.,t));return t*t*(3.-2.*t)
def g(n,c,w):return math.exp(-((n-c)/w)**2)
events=[(200.1,2.1,.62),(206.2,1.9,.75),(211.8,2.1,.46),(218.9,3.6,1.),(226.4,1.6,.62),(231.9,2.8,.98),(239.7,3.1,.91),(247.8,2.2,.94),(252.3,2.3,.57),(258.4,1.85,.65),(265.,.81,.28)]
def pressure(n,j=0):
 slip=(0.,2.2,.84,4.5)[j]
 env=ramp((n-195.)/4.)*ramp((END-n)*.25)
 p=.112+sum(power*g(n-slip,c,w) for c,w,power in events)
 return (.98,.73,.82,.43)[j]*p*env*min(1.,max(0.,speed(n)/91.)**.52)
def heat(n,j):
 return pressure(n,j)*(.84+.19*math.sin(2.3*n+4*j)+.16*math.cos(.79*n+1.1*j))
def grip(n):
 return .44*ramp((n-190)/9.)+.43*ramp((n-205)/30.)+.13*ramp((n-267)/6.)
if __name__=='__main__':
 for n in range(188,281,8):
  print(n,round(height(n),3),round(speed(n),3),round(pressure(n),2))
# The traction cables run at +/-0.26 in each bogie's local tangent.
# The auxiliary sensing strands are further out at +/-2.86 and stay clear.
corners=((-1,1),(1,1),(-1,-1),(1,-1))
def shoe_z(n):return -3.36-2.63*ramp((n-188.)/11.)
def shoe_x(n):return .683-.408*grip(n)
def power(n,j):
 return 275.*heat(n,j)+58.*heat(n-1.33,j)+22.*heat(n-3.41,j)+8.*heat(n-6.77,j)

