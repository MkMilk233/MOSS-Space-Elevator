"""Deterministic, non-ML exposure. Fine close passes get extra minimum paths.
SEV_REST is downtime per second rendered; never change system power settings."""
import os,time
def expose(s,n,feed='',samples=0):
 if samples:return
 if feed:
  lo,hi,sigma=47,158,.019
 elif n<=0:
  lo,hi,sigma=58,182,.019
 elif n<113:
  lo,hi,sigma=56,176,.019
  if 33<=n<=62:lo,hi,sigma=76,236,.016
 elif n<178:
  lo,hi,sigma=72,216,.0165
 elif n<311:
  lo,hi,sigma=85,232,.015
 elif n<340:
  lo,hi,sigma=93,251,.015
 elif n<401:
  lo,hi,sigma=148,364,.012
 elif n<424:
  lo,hi,sigma=103,278,.014
 else:lo,hi,sigma=96,242,.0145
 s.cycles.samples=hi;s.cycles.adaptive_min_samples=lo
 s.cycles.adaptive_threshold=sigma
 s.cycles.use_denoising=False
 s.cycles.use_preview_denoising=False
 s.cycles.max_bounces=2
def idle(start):
 factor=min(.44,max(0.,float(os.getenv('SEV_REST','0'))))
 seconds=time.monotonic()-start
 if factor>0:
  rest=max(.54,min(seconds*factor,13.))
  print('XV SCAN',round(seconds,2),'rest',round(rest,2),flush=True)
  time.sleep(rest)
