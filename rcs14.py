"""Camera-shutter integration of the terminal tugs' port and starboard jet roots."""
from brake import ramp
import math
def gate(k,n):
 spans={
 'yardTug':((335.4,349.48,.73),(350.5,355.5,.395)),
 'rescue':((443.53,456.86,1.04),(461.5,467.,.632)),
 'rescueTwin':((438.98,447.53,.65),(451.22,461.97,.824),(469.,474.66,.474))}
 return sum(f*ramp((n-a)/2.8)*ramp((b-n)/2.98) for a,b,f in spans[k])*(.932+.072*math.sin(n*1.567))
def positions(s,cam,n):
 from mathutils import Vector
 f=s.frame_current
 c=cam.matrix_world.copy()
 ships=[o for o in s.objects if 'rcs14' in o and gate(o['rcs14'],n)>.001]
 if not ships:return []
 ships.sort(key=lambda o:o.name)
 rig=[]
 for o in ships:
  m=o.matrix_world.to_3x3()
  for d in (-1.,1.):
   rig.append([list(m.col[1].normalized()),list(m.col[2].normalized()),float(m.col[0].length),gate(o['rcs14'],n)*(.784 if d<0 else 1.)])
 for delta in (-.5,.5):
  clk=f+delta*s.render.motion_blur_shutter
  s.frame_set(int(clk),subframe=clk-int(clk))
  transform=c@cam.matrix_world.inverted()
  i=0
  for o in ships:
   m=transform@o.matrix_world
   for d in (-1.,1.):
    rig[i].append(list(m@Vector((5.769*d,5.668,0.))))
    i+=1
 s.frame_set(f)
 return rig
