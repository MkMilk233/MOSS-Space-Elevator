"""Regenerate the three volumetric elements from local sources in this release."""
import argparse,struct,zlib,os,sys,subprocess as sp
from pathlib import Path
D=Path(__file__).resolve().parent
def check(path,shape,channels):
 if not path.exists():raise FileNotFoundError(f'{path.name} has not been simulated yet')
 with path.open('rb')as f:
  if channels==2:assert f.read(4)==b'J10G'
  assert struct.unpack('<3I',f.read(12))==shape,path
  raw=zlib.decompress(f.read())
 n=shape[0]*shape[1]*shape[2]*channels
 assert len(raw)==n,(path,len(raw),n)
 print('checked',path.name,shape,channels,flush=True)
def run():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('elements',nargs='*',help='deluge jet station, or leave blank for all')
 p.add_argument('--blender',default=os.getenv('BLENDER','blender'))
 p.add_argument('--check',action='store_true',help='Check existing outputs only')
 p.add_argument('--proof',action='store_true',help='Exercise the whole chain at lower resolution in work/flow-test')
 p.add_argument('--assets',type=Path,default=D,help='Asset root. Use the same root with render16.py --assets')
 p.add_argument('--deep',action='store_true',help='Decompress every file to check byte counts, rather than 3 per element')
 p.add_argument('--rest',type=float,default=.041,help='Extra pause between major GPU steps (seconds)')
 args=p.parse_args()
 selected=args.elements or ['deluge','jet','station']
 if any(s not in ['deluge','jet','station']for s in selected):p.error('Choose deluge, jet and/or station.')
 proof=args.proof
 root=D/'work/flow-test' if proof else args.assets.resolve()
 root.mkdir(exist_ok=True,parents=True)
 env=dict(os.environ,SEV13_CACHE=str(root),FLOW_ROOT=str(root),FLOW_PROOF=str(int(proof)),FLOW_REST=str(max(0.,args.rest)),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
 def execute(*cmd):
  if not args.check:sp.run([str(q)for q in cmd],env=env,cwd=D,check=True)
 def cmd(*flags):execute(sys.executable,'-u',*flags)
 def coverage(folder,lo,hi,ext,dims,c):
  names=[folder/f'{i:03d}.{ext}'for i in range(lo,hi+1)]
  missing=[name for name in names if not name.is_file() or name.stat().st_size<24]
  if missing:raise FileNotFoundError(missing[0])
  for i in (range(len(names))if args.deep else sorted(set((0,len(names)//2,len(names)-1)))):check(names[i],dims,c)
  print(folder.name,len(names),'frames',flush=True)
 if 'deluge'in selected:
  cmd('gas.py',*(['draft']if proof else []))
  coverage(root/('simtest'if proof else'sim3'),1,2 if proof else 120,'smk',(224,140,112)if proof else (448,280,224),1)
 if 'jet'in selected:
  cmd('jet/plume.py','--out',root/'jet',*(['--draft','--stop','2']if proof else[]))
  coverage(root/'jet',1,2 if proof else 96,'jet',(128,128,192)if proof else(224,224,384),2)
 if 'station'in selected:
  (root/'survey').mkdir(exist_ok=True)
  execute(args.blender,'-b','--factory-startup','--disable-autoexec','-t','3',D/'scenes/chase16.blend','--python-exit-code','1','-P',D/'hullscan15.py')
  n=2 if proof else 1
  cmd('voxel15.py',n)
  dims=tuple(q//n for q in (384,352,256))
  check(root/'breach'/f'blocks{n}.map',dims,1)
  # Proof mode exercises the boundary and two writes. A full exposure warms up from -47.
  cmd('sim15.py','--scale',n,'--delay',max(0.,args.rest),*(['--first','114','--last','119']if proof else []))
  coverage(root/'breach'/('look'if proof else'final'),118,119 if proof else 480,'se',dims,4)
 print('READY',root)
if __name__=='__main__':run()
