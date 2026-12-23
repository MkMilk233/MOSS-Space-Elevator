"""SEV-03 launch. Seeded fracture patches, ballistic ice plates and windborne frost.
Coordinates are in the launch scene's metres. Camera Z here is forward depth.
ice_layer produces a premultiplied, linear-light float16 RGBA texture.
"""
import cv2
import numpy as np
from functools import lru_cache


def _unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1.e-6)


def _clip(x):
    return np.clip(x, 0., 1.)


@lru_cache(None)
def _fractures():
    rng = np.random.default_rng(61023)
    # (release, count, origin relative to cabin, wake direction in XY,
    #  lateral entrainment, average downward entrainment, patch scale)
    # Separate, localized fracture events on the two forward feed assemblies,
    # the aft housings, feed runs underneath the sill and the inner joint.
    groups = [
        (.092,  27, (-21,-17.4,-2.1), (-.94,-.42),  6,  9, .64),
        (.135,  39, ( 22,-17.9,-2.6), ( .48,-.89), 10, 12, .85),
        (.228,  21, ( -7,-14.2,-2.5), ( .46,-.23),  6,  7, .62),
        (.329,  58, (-23,-17.2,-1.3), (-.84,-.51), 13, 15, 1.23),
        (.447,  44, ( 24,-16.6, -.9), ( .87,-.55), 14, 13, .81),
        (.467,  44, (-17,-17.1,-3.0), ( .38,-.92), 15, 10, .86),
        (.586,  53, ( 20,-18.2,-1.6), ( .36,-.91), 22, 18, 1.22),
        (.621,  33, ( 23, 14.7,-2.5), ( .82,-.53),  9, 10, .54),
        (.650,  72, (-23,-17.1,-2.2), (-.91,-.45), 16,  9, 1.27),
        (.673,  41, ( -6,-14.6,-2.8), ( .13,-.75),  7,  5, .76),
        (.765,  45, (  6,-14.6,-3.7), ( .41,-.93), 10,  7, .87),
        (.809,  30, (  2,-13.8,-3.7), (-.41,-.91), 10,  8, .58),
        (.909,  73, ( 24,-16.6,-1.8), ( .92,-.45), 18, 13, 1.16),
        (.974,  29, (-21, 14.1,-2.1), (-.93, .29), 11, 11, .71),
        (1.081, 42, (-19,-17.7,-2.1), ( .63,-.87), 19, 13, 1.07),
        (1.145, 34, ( 17,-17.1,-2.2), (-.15,-.89), 12,  8, .82),
        (1.272, 60, (-23,-16.3,-1.3), (-.94,-.38), 12, 10, 1.03),
        (1.335, 51, ( 24,-16.8,-1.6), ( .77,-.64), 11, 16, 1.10),
        (1.476, 30, (-10,-12.9,-3.2), (-.32,-.87), 11,  9, .78),
        (1.677, 67, ( 22,-17.5,-1.7), ( .43,-.92), 18, 12, 1.21),
        (1.823, 36, (-19,-17.9,-1.4), (-.11,-.98), 13,  8, .91),
        (1.908, 19, (  5,-14.3,-2.2), (-.13,-.88),  8,  7, .75),
        (2.105, 27, (-23,-17.2,-1.4), (-.83,-.49), 14, 10, .79),
        (2.325, 47, ( 24,-15.8,-2.2), ( .94,-.36), 12, 14, .98),
        (2.414, 23, (-17,-17.1,-2.1), ( .53,-.84),  9, 11, .67),
        (2.698, 30, (-22,-17.5,-1.3), (-.59,-.87), 16,  9, .96),
        (2.918, 25, ( 18,-17.6,-2.1), (-.57,-.79), 15, 14, .84),
        (3.284, 22, ( -5,-14.8,-2.9), ( .25,-.93), 10,  7, .63),
        (3.437, 51, ( 24,-16.7,-1.2), ( .77,-.65), 15,  9, 1.02),
        (3.565, 35, (-23,-17.4,-1.5), (-.91,-.42),  9, 12, .92),
        (3.859, 12, (-18,-17.7,-1.6), ( .44,-.89), 11, 10, .62),
        (4.071, 18, ( 22,-17.2,-2.1), ( .48,-.86), 14, 12, .76),
        (4.245, 16, ( -6,-14.5,-2.3), (-.45,-.81),  9,  7, .69),
    ]
    # The front shade breaks up at the reflected pressure impulse. Low
    # density pieces are blown obliquely into the camera side of the bay.
    groups += [
        (.184, 13, (-21,-17.9,-2.2), (-.19,-.98), 25,13,1.11),
        (.419, 23, ( 23,-17.3,-2.3), ( .82,-.67), 26,16,1.43),
        (.552, 21, ( -7,-14.6,-3.9), ( .35,-.95), 29,17,1.42),
        (.787, 17, (-23,-17.4,-2.3), (-.31,-.95), 23,17,1.37),
        (1.196,16, ( 22,-17.3,-2.6), ( .32,-.96), 31,19,1.53),
        (1.329,23, ( 24,-16.8,-2.7), ( .82,-.55), 21,16,1.25),
        (1.552,11, ( -5,-14.4,-3.4), (-.22,-.96), 28,16,1.21),
        (1.874,16, (-22,-17.9,-2.5), ( .17,-.95), 28,16,1.32),
        (2.271,21, ( 22,-17.9,-1.7), ( .63,-.89), 27,19,1.32),
        (2.838,13, ( -7,-14.3,-2.8), (-.11,-.95), 24,15,1.10),
        (3.148,13, ( 19,-17.1,-2.8), ( .58,-.84), 25,17,1.33),
    ]
    pool = []
    for start, count, center, direction, speed, down, scale in groups:
        r = rng.random((11,count))
        release = start + .19*r[0]**1.9 + (r[1]-.5)*.082
        offsets = (r[2:5].T-.5)*[2.78,1.19,1.58]
        p0 = np.asarray(center) + offsets
        # Backtrace the moving attachment, including its inherited velocity.
        u = release*(24./119.)
        p0[:,2] += -27.+4.2*u+72.8*u*u+124.*u**3
        diameter = (.064 + .249*r[5] + .37*r[5]**5 + .29*r[6]**8)*scale
        diameter[0] = scale*(1.06+.56*r[8,0])
        diameter[1] = scale*(.91+.32*r[8,1])
        wind = np.zeros_like(p0)
        wind[:,:2] = np.asarray(direction)*speed*(.65+.72*r[7,None].T)
        wind[:,:2] += 6.*rng.normal(size=(count,2))*(.62+.55*r[8,None].T)
        wind[:,2] = -down*(.39+1.12*r[9])
        wind *= (1.17-.42*np.minimum(1.,diameter[:,None]))
        v0 = rng.normal(size=(count,3))*[1.5,1.2,1.]
        v0[:,:2] += np.array(direction)*1.78
        v0[:,2] += (4.2+145.6*u+372.*u**2)*(24./119.)-1.65
        if speed>22:
            v0+=wind*np.array([.74,.86,.47])
            diameter[:3] *= 1.15
        else:
            v0+=wind*np.array([.22,.27,.18])
        pool.append(np.column_stack([release,p0,v0,wind,diameter]))
    data = np.concatenate(pool)
    # The first shock and the two front housings shed a few pieces. Late flakes are rare.
    pick = np.random.default_rng(17429)
    age0 = data[:,0]
    prob=np.interp(age0,[.08,.37,.85,1.18,1.48,1.82,2.3,2.83,3.11,4.8],[.29,.375,.24,.17,.26,.18,.094,.14,.063,.028])
    data=data[pick.uniform(size=len(age0))<prob].copy()
    data[:,10]*=.78
    n = len(data)
    axis = _unit(rng.normal(size=(n,3)))
    primary = _unit(rng.normal(size=(n,3)))
    secondary = _unit(np.cross(primary,rng.normal(size=(n,3))))
    omega = rng.uniform(2.8,9.7,n)/np.power(data[:,10]+.1,.34)
    angles = np.arange(7)[None,:]*(2.*np.pi/7.) + rng.uniform(-.22,.22,(n,7))
    scale = rng.uniform(.54,1.25,(n,7))*data[:,10,None]*.5
    u = scale*np.cos(angles)
    v = scale*np.sin(angles)*rng.uniform(.47,.97,(n,1))
    # No looping sprites. Spin and geometry come from each fragment's release.
    white=rng.uniform(.64,1.25,n)
    # Fracture notches are fixed on each edge, not re-randomised per frame.
    notch=rng.uniform(-.14,.054,(n,7,2))
    def fracture(a):
        b=np.roll(a,-1,axis=1)
        m=np.empty((n,7,3))
        m[:,:,0]=a
        m[:,:,1]=(.62*a+.38*b)*(1.+notch[:,:,0])
        m[:,:,2]=(.39*a+.61*b)*(1.+notch[:,:,1])
        return m.reshape(n,21)*.946
    return data, axis, primary, secondary, omega, fracture(u), fracture(v), white


def ice_layer(meta,z,w,h,tm,cam,fov):
    rgba=np.zeros((h,w,4),np.float32)
    data, axis, p, q, omega, u, v, white = _fractures()
    age = tm - data[:,0]
    active = (age>0)&(age<2.05)
    if not np.any(active):
        return rgba.astype('f2')
    data, axis, p, q, omega, u, v, white, age = [x[active] for x in (data,axis,p,q,omega,u,v,white,age)]
    eye = np.asarray(meta['eye'])
    f = w/fov
    diameter = data[:,10]
    # Linear drag toward the local exhaust slipstream. A thin lost skin is
    # entrained much faster than thick flakes. Gravity contributes -9.81 m/s².
    drag = .54/(.51+diameter)
    a = age[:,None]
    k = drag[:,None]
    wind = data[:,7:10].copy()
    wind[:,2] -= 9.81/drag
    bias = data[:,4:7]-wind
    decay = np.exp(-k*a)
    pos = data[:,1:4]+wind*a+bias*(1.-decay)/k
    vel = wind+bias*decay
    # Expansion and wake shear around each nozzle.
    phase = data[:,1]*1.382+data[:,2]*.42
    wake = np.stack((np.cos(phase+3.63*age),np.sin(phase+5.17*age),np.sin(phase+4.81*age)),axis=1)
    pos += .41*wake*np.minimum(a,1.)
    theta = (age*omega)[:,None]
    c,si = np.cos(theta),np.sin(theta)
    def spin(o):
        return c*o+si*np.cross(axis,o)+(1.-c)*np.sum(axis*o,axis=1,keepdims=True)*axis
    p,q=spin(p),spin(q)
    norm=np.cross(p,q)
    view=_unit(eye-pos)
    facing=abs(np.sum(norm*view,axis=1))
    key=np.array([-.04,.72,.693])
    sky=abs(norm@key)
    spec=np.maximum(0.,np.sum(norm*_unit(view+key),axis=1)**2)**18
    sun=.39+1.27*sky+2.2*spec+.31*(1.-facing)**2
    jets=np.array(meta['jets'])
    dist=np.linalg.norm(pos[:,None,:2]-jets[None,:,:2],axis=2).min(axis=1)
    heat=1./(1.+(dist/5.)**2)
    rgb=white[:,None]*(sun[:,None]*np.array([.836,.98,1.167])+heat[:,None]*np.array([.86,.411,.097]))
    rgba_a=.91*_clip(age/.065)*_clip((pos[:,2]+74.)/20.)*_clip((4.1-age)/.62)
    rgba_a*=.84+.16*_clip(facing/.2)
    lc=(pos-eye)@cam
    d=-lc[:,2]
    rgba_a*=np.exp(-.0017*np.maximum(d-80.,0.))
    x=w*.5+lc[:,0]/d*f
    y=h*.5-lc[:,1]/d*f
    # Tangents projected in camera space, keeping a small real edge thickness.
    proj=(u[:,:,None]*p[:,None,:]+v[:,:,None]*q[:,None,:])@cam
    depth=d[:,None]-proj[:,:,2]
    xx=w*.5+(lc[:,None,0]+proj[:,:,0])/depth*f
    yy=h*.5-(lc[:,None,1]+proj[:,:,1])/depth*f
    verts=np.stack((xx,yy),axis=2)
    size=f*diameter/d
    lc_v=(vel-np.array([-1.41,1.61,-.165]))@cam
    shutter=meta.get('shutter',.46)/24.
    dx=(lc_v[:,0]*d+lc_v[:,2]*lc[:,0])/d**2*f*shutter
    dy=-(lc_v[:,1]*d+lc_v[:,2]*lc[:,1])/d**2*f*shutter
    # Compensate for upward tilt of the camera tracked to the carriage.
    dy+=f*(.016+.034*tm)*shutter
    valid=(d>10.)&(x>0)&(x<w-1)&(y>0)&(y<h-1)&(rgba_a>.008)&(size>.20)
    for j in np.argsort(-d):
        if not valid[j]:continue
        if size[j]<3. and z[int(y[j]),int(x[j])]<d[j]-.09:continue
        trail=np.hypot(dx[j],dy[j])
        radius=int(max(2.,size[j]*.68+trail*.53+2.))
        x0=max(0,int(x[j])-radius)
        y0=max(0,int(y[j])-radius)
        x1=min(w,int(x[j])+radius+1)
        y1=min(h,int(y[j])+radius+1)
        sub=3 if size[j]>4 else 4
        shape=((y1-y0)*sub,(x1-x0)*sub)
        mask=np.zeros(shape,np.float32)
        vx,vy=dx[j]*sub,dy[j]*sub
        offset=np.array([x0,y0])
        if size[j]>=2.25:
            poly=(verts[j,::1 if size[j]>8 else 3]-offset)*sub
            n=max(2,min(13,int(trail*1.38+1.58)))
            # Supersample the integrated footprint over the open shutter.
            for b in (np.arange(n)+.5)/n-.5:
                hull=np.rint(poly+[b*vx,b*vy]).astype(np.int32)
                scan=np.zeros_like(mask)
                cv2.fillPoly(scan,[hull],1.)
                if size[j] > 8.:
                    # Broken faces catch broad white light on one edge. The
                    # fracture pattern remains fixed in local plate space.
                    cv2.fillPoly(scan,[hull[:10]],.714)
                    cv2.fillPoly(scan,[hull[9:16]],1.13)
                    cv2.polylines(scan,[hull[[0,9]]],False,.59,1)
                    cv2.polylines(scan,[hull],True,1.48,2)
                else:
                    cv2.polylines(scan,[hull],True,1.22,1)
                mask+=scan
            mask/=n
        else:
            a0=np.array([x[j]-x0,y[j]-y0])*sub
            v0=np.array([vx,vy])*.5
            width=max(1,round(size[j]*sub*(.26+.32*facing[j])))
            cv2.line(mask,tuple(np.rint(a0-v0).astype('i4')),tuple(np.rint(a0+v0).astype('i4')),1.,width)
            area=(size[j]*sub)**2*(.10+.29*facing[j])
            mask*=min(1.,area/(np.sum(mask)+.001))
        mask=cv2.resize(mask,(x1-x0,y1-y0),interpolation=cv2.INTER_AREA)
        mask*=float(.78*np.clip((2.05-age[j])*1.4,0.,1.))*rgba_a[j]*(z[y0:y1,x0:x1]>d[j]-.045)
        dst=rgba[y0:y1,x0:x1]
        alpha=np.minimum(mask,.96)
        dst*=1.-alpha[:,:,None]
        dst[:,:,:3]+=mask[:,:,None]*rgb[j]
        dst[:,:,3]+=alpha
    rgba=cv2.GaussianBlur(rgba,(0,0),max(.43,w*.000246))
    return rgba.astype('f2')
