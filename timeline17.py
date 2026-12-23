"""Build an editable, sample-locked three-timeline VSE project. Uses local media only.
Run in the video editor template, e.g. blender -b --app-template Video_Editing -P timeline17.py -- /path/to/reels
"""
from pathlib import Path
import bpy as b,sys,os
args=sys.argv[sys.argv.index('--')+1:]
U=Path(args[0]).expanduser().resolve()
project=U/'太空电梯-剪辑.blend'
pool=U/'剪辑素材'
S=pool/'分层';A=pool/'分轨';P=pool/'ProRes'
CUT=((26,80),(249,313))
TYPE=((13,95),(151,249),(354,456))
MARKS=[(0,'点火'),(26,'发射台下视'),(80,'外景'),(96,'穿环'),(210,'邻轨交会'),(249,'推进器复燃'),(313,'外景'),(355,'末段制动'),(441,'锁止'),(514,'抢修艇'),(636,'淡出'),(648,'幕后拆解'),(696,'白模'),(1344,'方格翻板'),(1382,'祝福')]
def tone(x,tag):
 x.color_tag='COLOR_%02d'%tag
 x.select=False
 return x
def clip(ed,c,media,txt,start,end,total=648,tag=6):
 assert media.is_file(),media
 x=ed.strips.new_movie(txt,str(media),c,1,fit_method='ORIGINAL')
 assert x.right_handle==total+1,(media,x.right_handle)
 x.left_handle_offset=start;x.right_handle_offset=total-end
 x.use_proxy=False;x.blend_type='REPLACE'
 assert (x.left_handle,x.right_handle)==(start+1,end+1)
 return tone(x,tag)
def rec(ed,c,media,txt,n,tag=4,pack=False):
 assert media.is_file(),media
 x=ed.strips.new_sound(txt,str(media),c,1);x.volume=1.;x.show_waveform=True
 if pack and not x.sound.packed_file:x.sound.pack()
 assert x.right_handle==n+1,(media,x.right_handle,n)
 return tone(x,tag)
def smooth(t):
 t=max(0.,min(1.,t))
 return t*t*(3.-2.*t)
def lettering(ed,num,enter,leave):
 t=ed.strips.new_image(['低温管路','交会速度','制动碎屑'][num-1],str(S/('旁注-%d.png'%num)),6,enter+1+696,fit_method='ORIGINAL')
 t.right_handle=leave+1+696;t.blend_type='ALPHA_OVER';t.alpha_mode='STRAIGHT'
 for i in [*range(enter,enter+10),*range(leave-10,leave)]:
  t.blend_alpha=min(smooth((i-enter)/9.),smooth((leave-1-i)/9.))
  t.keyframe_insert(data_path='blend_alpha',frame=i+1+696)
 assert (t.left_handle,t.right_handle)==(enter+1+696,leave+1+696)
 return tone(t,2)
def sequence(j):
 long=j==1;tall=j==2;size=(1440,2560)if tall else(3840,1728)
 word='竖屏' if tall else'横屏';N=1506 if long else 648
 s=b.context.scene if long else b.data.scenes.new('新建时间线')
 s.name=['01   横屏  /  正片与幕后','02   竖屏  /  正片','03   横屏  /  正片'][j-1]
 s.use_fake_user=True
 s.frame_start=1;s.frame_end=N;s.frame_step=1
 r=s.render;r.fps=24;r.fps_base=1.;r.resolution_percentage=100;r.resolution_x,r.resolution_y=size
 r.pixel_aspect_x=r.pixel_aspect_y=1.
 s.view_settings.view_transform='Standard'
 r.image_settings.media_type='VIDEO';r.image_settings.file_format='FFMPEG'
 r.ffmpeg.format='MPEG4';r.ffmpeg.codec='H264';r.ffmpeg.constant_rate_factor='PERC_LOSSLESS'
 r.ffmpeg.audio_codec='AAC';r.ffmpeg.audio_mixrate=48000;r.ffmpeg.audio_bitrate=320
 r.filepath='//自剪输出/太空电梯-'+word+('正片与幕后-' if long else '正片-')
 r.use_sequencer=True;s.sync_mode='AUDIO_SYNC';s.use_audio_scrub=False
 ed=s.sequence_editor_create()
 for f,label in MARKS:
  if f>=N or f==636 and not long:continue
  s.timeline_markers.new(label,frame=f+1)
 bg=S/('配乐-长.wav'if long else'配乐-短.wav')
 if bg.is_file():rec(ed,1,bg,'配乐',N,7,True)
 rec(ed,2,A/'原始音效与转场.wav' if long else S/(word+'音效.wav'),'机体、环境与转场' if long else '机体与环境',N,4)
 rec(ed,3,A/'紧急呼叫.wav','无线电与呼救',648,3)
 hero=clip(ed,4,P/('太空电梯-'+word+'连续主镜.mov'),'连续主镜',0,648)
 for k,(a,stop)in enumerate(CUT):
  clip(ed,5,P/('太空电梯-'+word+'正片.mov'),['D4   离架','D4   短时复燃'][k],a,stop,648,2)
 if long:
  f=P/'太空电梯-横屏正片与幕后.mov'
  clip(ed,7,f,'淡出',636,648,1506,8)
  clip(ed,4,f,'幕后拆解',648,696,1506,8)
  child=tone(ed.strips.new_movie('拆解底片',str(S/'拆解-无字幕.mov'),4,697,fit_method='ORIGINAL'),5)
  child.use_proxy=False;child.blend_type='REPLACE'
  assert (child.left_handle,child.right_handle)==(697,1345)
  for a,w in enumerate(TYPE):lettering(ed,a+1,*w)
  clip(ed,4,f,'翻板',1344,1382,1506,8)
  clip(ed,4,f,'片尾',1382,1506,1506,5)
 for i,name in enumerate(['','配乐','音效','无线电','主镜','D4 监控','拆解旁注','淡出']):
  if 0<i<=(7 if long else 5):ed.channels[i].name=name
 ed.active_strip=hero
 s['剪辑说明']='关闭第 5 轨可看连续主镜。第 1、2、3 轨依次为配乐、音效和无线电。'+('第 6 轨是幕后旁注。'if long else'')
 s.frame_set(1)
 return s
def build():
 if project.exists() and '--replace'not in args:raise FileExistsError(project)
 b.context.preferences.filepaths.save_version=0
 box=[sequence(i)for i in (1,2,3)]
 b.context.window.scene=box[0]
 b.data.texts.new('剪辑说明').write('太空电梯\n\n01　横屏正片与幕后　　02　竖屏正片　　03　横屏正片\n\n'+
 '第 1 轨为配乐，第 2 轨为音效，第 3 轨为无线电。关闭第 1 轨即可另配音乐。\n'+
 '第 4 轨保留连续主镜。第 5 轨的两段监控可单独关闭，分别位于第 27 至 80 帧和第 250 至 313 帧。\n'+
 '横屏长版从第 649 帧进入幕后，第 697 帧出现白模。第 6 轨的三处旁注可单独关闭，第 7 轨保留正片尾部的淡出。\n'+
 '移动工程时，请同时移动同目录下的“剪辑素材”文件夹，保持原有相对位置。')
 for area in b.context.window.screen.areas:
  if area.type!='SEQUENCE_EDITOR':continue
  v=area.spaces.active
  if hasattr(v,'show_region_ui'):v.show_region_ui=False
  if hasattr(v,'show_region_toolbar'):v.show_region_toolbar=False
  if v.view_type=='SEQUENCER':
   region=next(p for p in area.regions if p.type=='WINDOW')
   with b.context.temp_override(area=area,region=region):
    try:b.ops.sequencer.view_all()
    except RuntimeError:pass
 b.ops.wm.save_as_mainfile(filepath=str(project),compress=True,relative_remap=True)
 b.ops.file.make_paths_relative()
 b.ops.wm.save_as_mainfile(filepath=str(project),compress=True,relative_remap=False)
 print('SAVED',project,flush=True)
if __name__=='__main__':build()
