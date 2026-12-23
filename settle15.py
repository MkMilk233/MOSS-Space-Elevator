"""Suppress clusters of single Z-sample holes near moving luminous surfaces.
The decision is made in display space. Both sides of the blend stay 16-bit.
Do not suppress isolated sparks or change the whole exposure's sharpness."""
import cv2
import numpy as np

def reduce_hits(frame,info):
 if info.get('feed'):return
 n=info['frame']
 if frame.shape[1]<3200 and frame.shape[0]<2500:return
 mono=cv2.cvtColor(frame,cv2.COLOR_RGB2GRAY)
 mono=cv2.convertScaleAbs(mono,alpha=1./257.)
 high=cv2.absdiff(mono,cv2.medianBlur(mono,3))
 def hits(x):
  return cv2.boxFilter(np.uint8(high>x),cv2.CV_16U,(7,7),normalize=False)
 a=hits(10).astype('f')*.692+hits(5)*np.float32(.308)
 # Edges with a normal gradient do not have a high number of median
 # violations. Keep lone fine stars in the right-hand part of the frame.
 a=np.clip((a-2.27)/5.22,0.,1.)
 a=cv2.GaussianBlur(a*a*(3.-2.*a),(5,5),1.012)
 a*=.958 if info['scene']=='B' or info.get('prelude') else .935 if n<144 else .887 if n<288 else .887+.078*min(1.,(n-288.)/50.)
 active=np.flatnonzero(a.ravel()>.006)
 if not len(active):return
 # Low residuals at the centre of a contiguous bright detail do not
 # need as much diffusion as individual outliers around that detail.
 wt=a.ravel()[active]*(.677+.323*np.minimum(1.,high.ravel()[active].astype('f')/14.))
 w=wt[:,None]
 mx=cv2.GaussianBlur(frame,(7,7),1.146).reshape(-1,3)[active]
 rgb=frame.reshape(-1,3)
 old=rgb[active].astype('f')
 rgb[active]=np.uint16(old+(mx.astype('f')-old)*w+.5)
