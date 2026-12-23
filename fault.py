"""Guide contact and failing auxiliary thrust. Distances in metres, time in seconds.
A deterministic stream of hot fragments, rendered through the current camera shutter.
"""
from functools import lru_cache
import cv2
import numpy as np
from flightclock16 import state as running, OMEGA

# Time window, sleeve lip relative to the car, density and preferred tangent.
_RUB=((3.88,4.27, 16.11,-11.53, 8.12,1.,1.),
      (4.71,4.98, 16.11,-11.53, 8.12,.83,1.),
      (5.28,5.76, 16.11, 11.53,-4.67,1.,-1.),
      (6.31,6.55, 16.11, 11.53,-4.67,.75,-1.),
      (7.16,7.47,-16.11, 11.53,-4.67,.87,-1.),
      (8.35,8.72,-16.11, 11.53,-4.67,.76,-1.))


@lru_cache(None)
def _turnings(i):
    start, end, x, y, z, amount, side = _RUB[i]
    rand = np.random.default_rng(1977+i*79)
    clusters=int(26*amount*(end-start))+3
    # Stick-slip emission: a few tightly grouped streaks, more diffuse material in between.
    centres = np.linspace(start+.015,end-.012,clusters)+rand.uniform(-.009,.009,clusters)
    group = rand.integers(0,clusters,int((end-start)*1320*amount))
    count = len(group)
    born = np.clip(centres[group]+rand.normal(0.,.008,count),start,end)
    born[::5] = rand.uniform(start,end,len(born[::5]))
    angle = np.arctan2(y,x) + side*(.83 + rand.uniform(-.44,.44,clusters)[group])
    angle += rand.normal(.0,.21,count)
    radial = rand.uniform(.72,1.19,count)
    source = np.column_stack([x+radial*np.cos(angle), y+radial*np.sin(angle),
                              z+rand.uniform(-.17,.14,count)])
    # Tangential exit clears the shoe. Fast azimuthal scatter and differential inherited speed.
    phi = angle + side*rand.uniform(-.4,.94,count)
    launch = rand.uniform(6.,25.,clusters)[group] * rand.uniform(.38,1.56,count)
    vel = np.column_stack([launch*np.cos(phi),launch*np.sin(phi),rand.uniform(.21,.94,count)])
    vel[::15,2] = -rand.uniform(.02,.17,len(vel[::15,2]))
    size = rand.random(count)**3
    life = rand.uniform(.077,.295,count)+size*.207
    heat = (.30+27.*size**1.46)*rand.uniform(.64,1.27,clusters)[group]
    phase = rand.random(count)*6.283
    return source,born,vel,life,heat,phase


def _project(coords,camera,xyz,focal,w,h):
    v=(coords-xyz)@camera
    z=-v[:,2]
    scale=focal/np.maximum(1.,z)
    return np.column_stack([w*.5+v[:,0]*scale,h*.5-v[:,1]*scale]),z


def friction(meta,z,w,h,tm,cam,fov):
    """Return per-pixel hot metal radiance, before bloom and tone mapping."""
    if not (3.86 < tm < 9.24):
        return np.zeros((h,w),dtype=np.float16)
    out=np.zeros((h,w),dtype=np.float32)
    cabin=np.array(meta['origin'])
    eye=np.array(meta['eye'])-cabin
    base_height,speed=running(tm)
    assert abs(float(cabin[2])-base_height)<.012,(tm,cabin,base_height)
    motion_scale=max(.62,float(meta.get('rate',1.)))
    shutter=meta.get('shutter',.335)
    half=shutter*motion_scale/48.
    for idx,(start,end,*_) in enumerate(_RUB):
        if tm<start-half or tm>end+.51:
            continue
        source,born,vel,life,heat,phase=_turnings(idx)
        age=tm-born
        seen=(age>=-half)&(age<=life)
        if not seen.any():
            continue
        age=np.maximum(age[seen],.00001)
        v=vel[seen].copy()
        # After shearing, a fragment keeps the velocity at ejection. The
        # decelerating car no longer drags it. Project back to its moving frame.
        at_birth,vbirth=running(tm-age)
        vz=vbirth*(1.-v[:,2])
        v[:,2]=vz-speed
        q=source[seen]+v*age[:,None]
        q[:,2]+=at_birth-base_height+speed*age
        q[:,0]-=OMEGA*vz*age*age
        v[:,0]-=2.*OMEGA*vz*age
        power=heat[seen]*(1.-age/life[seen])**1.44
        power*=.87+.11*np.cos(37.*age+phase[seen])+.12*np.sin(63.*age+phase[seen]*.33)
        centre,depth=_project(q,cam,eye,w/fov,w,h)
        # Where metadata is available, include instantaneous camera rotation and
        # parallax in the shutter span. Otherwise use the car-following approximation.
        if 'beforeCam' in meta and 'afterCam' in meta:
            def neighbour(key,sign):
                m=meta[key]
                target=np.array(m['eye'])-m['origin']
                pts,_=_project(q+sign*v*motion_scale/24.,np.asarray(m['basis']),target,w*m['lens']/36.,w,h)
                return pts
            delta=.25*shutter*(neighbour('afterCam',1.)-neighbour('beforeCam',-1.))
        else:
            edge,_=_project(q+half*v,cam,eye,w/fov,w,h)
            delta=edge-centre
        # Avoid a near-zero projection becoming an artificial screen-length streak.
        length=np.linalg.norm(delta,axis=1)
        delta*=np.minimum(1.,.029*w/np.maximum(.001,length))[:,None]
        power*=np.clip(68./np.maximum(9.,depth),.28,1.61)
        power*=np.clip((1.+length*.092*1920./w)**(-.64),.29,1.)
        shown=(depth>5.)&(power>.064)&(centre[:,0]>=1.)&(centre[:,0]<w-1.)&(centre[:,1]>=1.)&(centre[:,1]<h-1.)
        sel=np.flatnonzero(shown)
        if not len(sel):
            continue
        # Bright chips last, preserving their colour in a shower of fainter slivers.
        ids=sel[np.argsort(power[sel])]
        head=centre-delta*np.minimum(1.,age/max(.00001,half))[:,None]
        tail=centre+delta
        # Sample each streak at five shutter offsets. Suppress occluded segments,
        # especially where fast-moving girders pass in front of a long spark.
        probes=np.linspace(0.,1.,5)
        xy=head[:,None,:]+(tail-head)[:,None,:]*probes[None,:,None]
        xx=np.clip(np.rint(xy[:,:,0]).astype(np.int32),0,w-1)
        yy=np.clip(np.rint(xy[:,:,1]).astype(np.int32),0,h-1)
        tz=depth[:,None]-(v@cam)[:,2,None]*half*(2.*probes-1.)
        valid=z[yy,xx]+.126>=tz
        for j in ids:
            yes=np.flatnonzero(valid[j])
            if not len(yes):
                continue
            width=max(1,round((1.02 if power[j]>6.8 else .66)*w/1919.))
            for segment in np.split(yes,np.flatnonzero(np.diff(yes)>1)+1):
                a,b=segment[0],segment[-1]
                first=xy[j,a];last=xy[j,b]
                point1=(int(np.rint(first[0]*16.)),int(np.rint(first[1]*16.)))
                point2=(int(np.rint(last[0]*16.)),int(np.rint(last[1]*16.)))
                cv2.line(out,point1,point2,float(power[j]),width,cv2.LINE_8,4)
    # Slightly larger bloom at incandescent fracture points. Main lens scatter is in grade.frag.
    if out.max()>.01:
        out=cv2.GaussianBlur(out,(0,0),max(.49,w/3070.))
        out+=.15*cv2.GaussianBlur(out,(0,0),max(.95,w/890.))
    return out.astype(np.float16)
