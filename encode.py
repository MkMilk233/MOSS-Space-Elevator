"""FFmpeg wrapper for simple linear review exports."""
import os,sys,subprocess as sp,json
from pathlib import Path
D=Path(__file__).resolve().parent
rate=24
decor=['-color_range','tv','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709']
prtag=['-bsf:v','prores_metadata=color_primaries=bt709:color_trc=bt709:colorspace=bt709']
fast=['-movflags','+faststart+write_colr']
def run(*args):
 print('writing',args[-1],flush=True)
 sp.run(['ffmpeg','-nostdin','-loglevel','error','-y',*args],check=True,cwd=D)
def framecount(p):
 r=sp.run(['ffprobe','-loglevel','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',p],capture_output=True)
 try:return int(r.stdout)
 except ValueError:return -1
def joinlist(dst,entries):
 # Container durations can be rounded to whole milliseconds by an edit list.
 # Use differences of cumulative frame boundaries so roundoff cannot accumulate.
 lines=['ffconcat version 1.0'];total=ticks=0
 for item,frames in entries:
  assert type(frames) is int and frames>0
  total+=frames
  end=round(total*1000000/rate)
  lines.extend(['file '+item,'duration %.6f'%((end-ticks)/1.e6)])
  ticks=end
 assert total>0
 dst.write_text('\n'.join(lines)+'\n',encoding='utf8')
def clock(p,n):
 data=json.loads(sp.check_output(['ffprobe','-loglevel','error','-select_streams','v:0','-show_entries','stream=avg_frame_rate,time_base,duration_ts:packet=pts,dts','-of','json',p]))
 info,=data['streams'];a,b=map(int,info['time_base'].split('/'))
 assert b%(rate*a)==0
 delta=b//(rate*a)
 assert info['avg_frame_rate']=='24/1'and info['duration_ts']==delta*n,(p,info)
 pts=sorted(x['pts'] for x in data['packets'])
 dts=[x['dts'] for x in data['packets']]
 assert pts==list(range(0,n*delta,delta)) and all(y-x==delta for x,y in zip(dts,dts[1:])),(p,info)
