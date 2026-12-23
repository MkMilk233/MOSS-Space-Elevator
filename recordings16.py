"""Rebuild the ten mechanical stems from local, separately acquired field recordings."""
from pathlib import Path
import argparse,sys,os,subprocess as sp,hashlib,shutil,json
D=Path(__file__).resolve().parent
def digest(p):
 with p.open('rb')as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def localize(location,entries):
 dest=D/'sound/assets'
 dest.mkdir(parents=True,exist_ok=True)
 missing=[]
 for row in entries:
  name=row['name']
  assert Path(name).name==name and name.endswith(('.mp3','.ogg'))
  target=dest/name
  if target.is_file():
   if digest(target)!=row['sha256']:raise ValueError('Check your recording '+name)
   continue
  if not location or not (location/name).is_file():missing.append(name);continue
  if digest(location/name)!=row['sha256']:raise ValueError('Source differs '+name)
  shutil.copyfile(location/name,target)
 if missing:raise SystemExit(f'Missing {len(missing)} recordings. See sound/recordings.json. Use --source with a directory named by the name column.')
 print('Verified',len(entries),'input recordings')
def main():
 a=argparse.ArgumentParser(description=__doc__)
 a.add_argument('--source',type=Path,help='Local folder with authorized source audio files')
 a.add_argument('--check',action='store_true')
 args=a.parse_args()
 localize(args.source,json.loads((D/'sound/recordings.json').read_text('utf8')))
 if args.check:return
 base=D/'work/room'
 base.mkdir(exist_ok=True,parents=True)
 env=dict(os.environ,SEV13_CACHE=str(base),SEV_BASE_MIX=str(base/'mix24'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONUTF8='1')
 env.pop('PYTHONPATH',None)
 def invoke(script,*flags):sp.run([sys.executable,'-u',str(D/script),*flags],env=env,cwd=D,check=True)
 invoke('sound/sound_edit.py','--check','--output',str(base/'sound'))
 invoke('leadmix.py')
 invoke('sound14.py','--fresh')
 out=base/'mix27'
 import numpy as np,wave
 def pcm(p):
  with wave.open(str(p))as w:
   assert (w.getsampwidth(),w.getframerate(),w.getnchannels(),w.getnframes())==(3,48000,2,1296000)
   v=np.frombuffer(w.readframes(w.getnframes()),np.uint8).reshape(-1,3).astype(np.int32)
   return ((v[:,0]+256*v[:,1]+65536*v[:,2]+8388608)%16777216)-8388608
 s=sorted(out.glob('[01]?_*.wav'))
 assert len(s)==10 and np.array_equal(sum(pcm(p)for p in s),pcm(out/'fx.wav'))
 (D/'mix27').mkdir(exist_ok=True)
 for p in s+[out/'fx.wav']:shutil.copyfile(p,D/'mix27'/p.name)
 print('10 exact stems • 24-bit PCM • 48 kHz • 27 s')
 print('Mechanical print',digest(out/'fx.wav'))
if __name__=='__main__':main()

