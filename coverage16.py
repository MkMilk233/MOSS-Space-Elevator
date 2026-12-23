"""Camera and sequence labels, using zero-based cut frames."""
from pathlib import Path
from functools import lru_cache
import sys,os,json,math,numpy as np
D=Path(__file__).resolve().parent
M=Path(os.environ.get('XVI_STUDIO',os.environ.get('SEV13_CACHE',D)))
def label(k,n):return 'pre_A%03d'%(n+72) if n<=0 else 'film_%s%03d'%(k,n)
def show(i):
 k,n=('B',i+1) if i<96 else ('A',i-167)
 return k,n
def hidename(i):
 k,n=show(i)
 return 'P%03d'%(n+72) if n<=0 else '%s%03d'%(k,n)
def isfeed(i):return 26<=i<80 or 249<=i<313
def live(i):
 k,n=show(i)
 return 'aux_%s%03d'%(k,n) if isfeed(i) else label(k,n)
