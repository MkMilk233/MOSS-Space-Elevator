"""Pressure waves and their low-frequency return through the tower."""
import numpy as np
from sound import sound_edit as e
F=e.SR
body=[(8,-96),(19,-38),(26,-18),(33,-4),(46,1.1),(79,2.3),(143,-2),(226,-13),(480,-26),(930,-56),(2200,-96)]
damp=[(11,-77),(21,-31),(31,-5),(48,.63),(72,.64),(110,-2),(189,-13),(277,-26),(1220,-96)]
# name, label, source, start, take, duration, varispeed, level at loudest 80ms, pan, filter, envelope
strokes=[
 ('08_structure','泄压 · 第一波','rumbles',.271,3.135,2.462,.734,-20.67,-.014,body,.097,1.424),
 ('08_structure','泄压 · 二次回振','haul',.893,6.011,1.62,.581,-27.17,-.036,damp,.062,1.087)]
def notes():
 return [[key,title,src,t,round(F*t),take,span,scale,level,0.,pan,.47,eq,aa,release,'launch and tower return'] for key,title,src,t,take,span,scale,level,pan,eq,aa,release in strokes]
def norm(a,lev,pan):
 a=a.copy()
 m=a.mean(axis=1,keepdims=True)
 a=.31*a+.69*m
 a*=np.sqrt([1.-pan,1.+pan])
 return a*e.gain(lev)/max(1.e-9,e.max_rms(a))
def add(bus):
 early=np.zeros((2,F*4,2),'d')
 for key,title,src,t,take,span,scale,level,pan,eq,aa,release in strokes:
  size=int(round(span*F))
  a=e.varispeed(e.load(src),round(take*F),size,scale)
  envelope=e.gate(np.arange(size)/F,0.,span,aa,release)[:,None]
  a=e.equalize(a*envelope,eq)*envelope
  i=round(t*F)
  early[0,i:i+size]+=norm(a,level,pan)
 # Only the pressure wave excites the short structural return.
 h=e.transfer('tower')[:round(2.12*F)]
 wet=e.convolve(early[0,:F].mean(axis=1,keepdims=True),h)
 wet=e.equalize(wet,damp)
 env=e.gate(np.arange(len(wet))/F,0.,len(wet)/F,.03,.861)[:,None]
 early[1,:len(wet)]=norm(wet*env,-27.94,-.086)
 out=bus[:,:4*F]
 for src,dst in enumerate((7,6)):out[dst]+=early[src]
 # Never force the limiter to turn the ignition into a flat top.
 print('Tower / return PEAK',e.db(np.abs(early).max()),'Ignition peak',e.db(abs(out.sum(0)).max()),flush=True)
 return early

