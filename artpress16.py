"""Render isolated structures and print the fourteen-page field guide."""
from pathlib import Path
import sys,os,argparse,subprocess as sp
D=Path(__file__).resolve().parent
def run():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--blender',default=os.getenv('BLENDER','blender'))
 ap.add_argument('--samples',type=int,default=72)
 ap.add_argument('--cpu',action='store_true')
 ap.add_argument('--width',type=int,default=3040)
 ap.add_argument('--threads',type=int,default=3)
 ap.add_argument('--force',action='store_true')
 ap.add_argument('--print-only',action='store_true')
 ap.add_argument('details',nargs='*')
 a=ap.parse_args()
 env=dict(os.environ,XVI_STUDIO=str(D),SEV13_CACHE=str(D),ATLAS_SPP=str(a.samples),ATLAS_WIDTH=str(a.width),ATLAS_THREADS=str(a.threads),ATLAS_CPU=str(int(a.cpu)),SEV_REST='.20',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
 if a.force:env['ATLAS_FORCE']='1'
 def call(*cmd):sp.run([str(q)for q in cmd],cwd=D,env=env,check=True)
 if not a.print_only:
  call(a.blender,'-b','--factory-startup','--disable-autoexec','-t',a.threads,D/'scenes/chase16.blend','--python-exit-code',1,'-P',D/'atelier16.py','--','print',*a.details)
  call(sys.executable,'-u',D/'atelierplate16.py',*a.details)
 if not a.details:call(sys.executable,'-u',D/'book17.py')
if __name__=='__main__':run()
