"""Apply a separately verified aperture / motion sample. No neighbourhood estimation.
An independent exposure in lens/ is optional. A damaged depth channel with no verified
replacement always fails closed. D4 bracket calibration is handled separately.
"""
import json,os,sys,hashlib
from pathlib import Path
import numpy as np
import OpenEXR

def missing(root,keys,reference=False):
 centers=[]
 for k in keys:
  path=root/('lens'if reference else 'plates')/(k+'.exr')
  with OpenEXR.File(str(path)) as f:
   assert f.header(1)['name']=='ViewLayer.Depth'
   z=next(iter(f.channels(1).values())).pixels
   assert np.isfinite(z).all(),k
   if np.min(z)<=0:centers.append(int(k[-3:])-(72 if k.startswith('pre')else 0))
 return centers

def measure_frozen(p,md,check,ref):
 t=p.parent.parent/'lens_static'/p.name
 frozen=json.loads(t.with_suffix('.json').read_text(encoding='utf-8-sig'))
 assert frozen.get('frozen') and frozen['bytes']==t.stat().st_size
 assert frozen['input']==md['sha256'] and frozen['sha256']==hashlib.sha256(t.read_bytes()).hexdigest()
 for key in ('count','scene','shot','gate','offset','samples'):
  assert frozen[key]==check[key],(p,key)
 for key in ('eye','origin','basis','lens','focus','aperture','shutter'):
  assert np.max(np.abs(np.array(frozen[key])-check[key]))<(.0045 if key in ('eye','origin','focus')else .00014),(t,key)
 with OpenEXR.File(str(t))as f:
  assert f.header(1)['name']=='ViewLayer.Depth'
  mid=next(iter(f.channels(1).values())).pixels
  err=ref<=0.
  assert np.isfinite(mid).all() and mid.shape==ref.shape and np.min(mid[err])>0 and int(err.sum())<64,(p,'frozen')
  ref[err]=mid[err]
 return frozen['sha256']

def evaluate(p,md,z,folder='lens',audit=None):
 assert z.ndim==2 and min(z.shape)>0
 dest=p.parent.parent/folder/p.name
 hdr=dest.with_suffix('.json')
 if dest.is_file() or hdr.is_file():
  assert hdr.is_file()and dest.is_file()and p.stem.startswith(('pre_A','film_A'))and not md.get('feed'),p
  check=json.loads(hdr.read_text(encoding='utf-8-sig'))
  assert check['shot']==md['frame']-md.get('prelude',0)and check['scene']==md['scene']=='A'
  assert check['offset']==0 and check['count']==1 and check['bytes']==dest.stat().st_size
  for field in ['eye','origin','basis','lens','focus','shutter']:
   err=np.max(np.abs(np.array(md[field])-check[field]))
   assert err<(.0045 if field in ('eye','origin','focus')else .00014),(dest,field,err)
  with OpenEXR.File(str(p),header_only=True) as raw:assert check['samples']==int(raw.header(0)['cycles.ViewLayer.samples'])
  with OpenEXR.File(str(dest))as dark:
   assert dark.header(1)['name']=='ViewLayer.Depth'and len(dark.parts)==2
   ref=next(iter(dark.channels(1).values())).pixels.copy()
  assert ref.shape==z.shape==tuple(check.get('gate',[3840,1728])[::-1]) and ref.dtype==z.dtype==np.dtype('float32')
  assert np.isfinite(ref).all() and not check.get('frozen')
  frozen={}
  if ref.min()<=0:
   defect=ref<=0.
   frozen={'frozen':int(defect.sum()),'doubled':int(np.sum(defect&(z<=0.))),'static_hash':measure_frozen(p,md,check,ref)}
  assert ref.min()>0,(p,'invalid optical depth',ref.min())
  assert np.isfinite(z).all(),p
  few=bool(md.get('handset') or check.get('invalid_only'))
  if few and 'input' in check:
   assert check['input']==md['sha256'] and check['sha256']==hashlib.sha256(dest.read_bytes()).hexdigest(),p
  if audit is not None or few:
   neg=int(np.count_nonzero(z<=0.))
   diff=np.abs(z-ref)/np.maximum(.1,np.minimum(z,ref))
   err=int((diff>.01).sum());loss=float(err/z.size)
   d=dict(backend=check['backend'],nonpositive=neg,raw_min=float(z.min()),min=float(ref.min()),max=float(ref.max()),
          rel1=loss,err1=err,changed=int(np.count_nonzero(ref!=z)),n=int(z.size))
   d.update(frozen)
   if audit is not None:audit[p.stem]=d
  if few:
   assert loss<.005 and neg<max(64,z.size*.0002),(p,loss,neg)
   # Preserve every valid range and the complete beauty image.
   bad=z<=0.
   z=z.copy()
   z[bad]=ref[bad]
  else:z=ref
 assert np.isfinite(z).all() and z.min()>0.,(p,'invalid depth; no verified lens plate',z.min())
 return z

def audit():
 C=Path(os.getenv('SEV13_CACHE',Path(__file__).parent))
 pilot='pilot'in sys.argv
 f='zpilot'if pilot else 'lens'
 if hasattr(OpenEXR,'set_global_thread_count'):OpenEXR.set_global_thread_count(1)
 rows={}
 items=sorted((C/f).glob('*.json'))
 print('INDEPENDENT LENSES',len(items),flush=True)
 for j,hdr in enumerate(items):
  p=C/'plates'/hdr.with_suffix('.exr').name
  if '--partial'in sys.argv and not p.with_suffix('.json').is_file():continue
  md=json.loads(p.with_suffix('.json').read_text())
  with OpenEXR.File(str(p))as raw:
   assert raw.header(1)['name']=='ViewLayer.Depth'
   z=next(iter(raw.channels(1).values())).pixels
   ref=evaluate(p,md,z,folder=f,audit=rows)
  d=rows[p.stem]
  if pilot or (j+1)%24==0 or d['rel1']>.004:print(p.stem,j+1,d,flush=True)
 assert len(rows)>0
 peaks=sorted((r['rel1'],k)for k,r in rows.items())
 count=sum(r['nonpositive']for r in rows.values())
 total=sum(r['n']for r in rows.values())
 print('CHECKED',len(rows),'worst',peaks[-3:],'bad samples',count,'of',total,flush=True)
 dest=C/(f+('Partial'if '--partial'in sys.argv else '')+'15.json')
 dest.write_text(json.dumps(rows),encoding='utf8')
 if pilot:assert len(rows)==12 and peaks[-1][0]<.0005,peaks[-1]
 if not pilot and '--partial'not in sys.argv:assert peaks[-1][0]<.005,peaks[-1]
 print('VERIFIED LENSES',len(rows),flush=True)
if __name__=='__main__':audit()
