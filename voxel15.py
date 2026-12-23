from pathlib import Path
from breaches15 import *
import sys,os,zlib,struct
import moderngl as gl
def voxel(folder,d=1):
 mesh=np.load(folder/'survey/shell.npy')
 ctx=gl.create_standalone_context(require=430)
 shape=tuple(q//d for q in dims);cnt=np.prod(shape)
 surf=ctx.buffer(mesh.astype('f4',copy=False).tobytes())
 surf.bind_to_storage_buffer(0)
 vox=ctx.texture3d(shape,1,bytes(int(cnt*4)),dtype='u4')
 vox.bind_to_image(0,read=True,write=True)
 shader=ctx.compute_shader(Path(__file__).with_suffix('.glsl').read_text(encoding='utf-8-sig'))
 shader['h'].value=pitch*d;shader['count'].value=len(mesh);shader['lo'].value=tuple(origin)
 shader.run((len(mesh)+127)//128);ctx.memory_barrier()
 a=np.frombuffer(vox.read(),dtype='u4').reshape(shape[::-1]).astype('uint8')
 ctx.release()
 dest=folder/'breach';dest.mkdir(exist_ok=True)
 (dest/f'blocks{d}.map').write_bytes(struct.pack('<3i',*shape)+zlib.compress(a.tobytes(),1))
 print('MASK',shape,a.sum(),'cells')
 for i,v in enumerate(V):
  axis=v[4:7];r=v[3]
  print(i,end=' ')
  for t in [0.,.5,.9,1.3,1.6,2.,2.6]:
   x,y,z=np.int32((v[:3]+axis*t*r-origin)/(pitch*d))
   print('%.2f'%a[z-2:z+3,y-2:y+3,x-2:x+3].mean(),end=' ')
  print()
if __name__=='__main__':
 folder=Path(os.environ['SEV13_CACHE'])
 for i in sys.argv[1:] or ['1','2']:voxel(folder,int(i))
