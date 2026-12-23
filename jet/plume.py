"""SEV13 | Hot exhaust volumes for the launch, four independent twin-engine packs.

python jet/plume.py --out PATH
Read with bind_jet(context, program, folder, output_frame), release after draw.
Frame 0 is the empty texture used in the orbital sequence. No PyOpenGL needed.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse
import math
import os
import struct
import time
import zlib

import moderngl as gl
import numpy as np

D = Path(__file__).resolve().parent
HEADER = struct.Struct('<4s3I')
MAGIC = b'J10G'
CACHE = Path(os.environ.get('SEV13_CACHE', D.parent)) / 'jet'


def bind_jet(ctx, cloud, folder, frame_no):
    """Bind the local flow atlas. The caller owns the returned texture."""
    if frame_no == 0:
        dims = (1, 1, 1)
        data = bytes(2)
    else:
        path = Path(folder) / f'{frame_no:03}.jet'
        packet = path.read_bytes()
        magic, x, y, z = HEADER.unpack_from(packet)
        if magic != MAGIC:
            raise ValueError(f'Incompatible gas atlas: {path}')
        dims = (x, y, z)
        data = zlib.decompress(memoryview(packet)[HEADER.size:])
        if len(data) != x*y*z*2:
            raise ValueError(f'Incomplete gas atlas: {path}')
    tex = ctx.texture3d(dims, 2, data, dtype='f1')
    tex.repeat_x = tex.repeat_y = tex.repeat_z = False
    tex.filter = gl.LINEAR, gl.LINEAR
    tex.use(14)
    cloud['jetFlow'].value = 14
    return tex


def dump(folder, frame, dims, data):
    path = folder / f'{frame:03}.jet'
    packet = HEADER.pack(MAGIC, *dims) + zlib.compress(data, 1)
    tmp = path.with_suffix('.part')
    tmp.write_bytes(packet)
    tmp.replace(path)
    return len(packet)


def simulate(out, draft=False, stop=96, sub=None, res=None):
    # 4 packs in one 2x2 atlas. Each chamber has its own open boundaries.
    out.mkdir(parents=True, exist_ok=True)
    width, length = res or ((64, 192) if draft else (112, 384))
    if width <= 0 or length <= 0 or not 1 <= stop <= 96 or (sub is not None and sub < 1):
        raise ValueError('Need positive dimensions/substeps and a last frame from 1 to 96')
    dims = (width*2, width*2, length)
    pitch = (24.0/width, 24.0/width, 128.0/length)
    nsub = sub or (5 if draft else 10)
    pressure_iters = 6 if draft else 8
    frame_dt = 119./(95.*24.)
    dt = frame_dt/nsub
    groups = tuple((n+j-1)//j for n, j in zip(dims, (8, 4, 4)))
    start = time.perf_counter()
    ctx = gl.create_standalone_context(require=430)

    def field(k, dtype='f2', clear=False):
        data = bytes(math.prod(dims)*k*(2 if dtype == 'f2' else 1)) if clear else None
        obj = ctx.texture3d(dims, k, data, dtype=dtype)
        obj.repeat_x = obj.repeat_y = obj.repeat_z = False
        obj.filter = gl.LINEAR, gl.LINEAR
        return obj

    # Current state, semi-Lagrangian prediction, corrected state. After the
    # correction we can reuse the predictor as a curl/divergence target.
    state, guess, updated = field(4,clear=True), field(4), field(4)
    species = field(2,clear=True)
    adv_species = field(2)
    new_species = field(2)
    pressure = [field(1,clear=True),field(1)]
    packet = field(2,'f1')
    shutter = field(2)
    shutter.bind_to_image(4,read=True,write=True)
    lut_bytes = np.random.default_rng(73019).integers(0,256,(64,64,64,3),dtype=np.uint8).tobytes()
    lut = ctx.texture3d((64,64,64),3,lut_bytes,dtype='f1')
    lut.filter = gl.LINEAR,gl.LINEAR
    lut.repeat_x = lut.repeat_y = lut.repeat_z = True
    lut.use(5)

    source = (D/'transport.glsl').read_text(encoding='utf-8-sig')
    def make(stage):
        shader = ctx.compute_shader('#version 430 core\n#define '+stage+'\n'+source)
        for k,v in {'dt':dt,'dx':pitch,'dims':dims}.items():
            if k in shader:
                shader[k].value = v
        return shader
    pred,adv,div,jac,proj,expose,pack = map(make,'TRACE CORRECT CURL RELAX PROJECT EXPOSE STORE'.split())

    def run(shader, sec):
        if 'sec' in shader:
            shader['sec'].value = sec
        shader.run(*groups)
        ctx.memory_barrier()

    print('Jet solver',ctx.info['GL_RENDERER'],dims,f'{dt:.6f}s/step',
          f'{math.prod(dims)*46/1048576:.1f} MiB fields',flush=True)
    # Prime the low pilot flow before the camera opens.
    # At final quality store the RMS heat and concentration
    # of seven subframes over the 56% camera shutter. Keep exposure centred
    # on the camera sample, using a trapezoid at fractional end steps.
    half=min((nsub-1)//2, round(.28*nsub))
    weights = np.maximum(0., np.minimum(1., .28*nsub+.5-np.abs(np.arange(-half,half+1))))
    weights /= weights.sum()
    queue = []
    saved = 0
    with ThreadPoolExecutor(max_workers=2) as pool:
        for frame in range(-3,stop+1):
            for step in range(nsub):
                sec = (frame-1)*frame_dt-(nsub-1-step-half)*dt
                state.use(0)
                species.use(1)
                guess.bind_to_image(0,read=False,write=True)
                adv_species.bind_to_image(1,read=False,write=True)
                run(pred,sec)
                guess.use(2)
                adv_species.use(3)
                updated.bind_to_image(0,read=False,write=True)
                new_species.bind_to_image(1,read=False,write=True)
                run(adv,sec)
                species,new_species = new_species,species
                updated.use(0)
                species.use(1)
                guess.bind_to_image(0,read=False,write=True)
                run(div,sec)
                guess.use(2)
                for i in range(pressure_iters):
                    pressure[i%2].use(4)
                    pressure[1-i%2].bind_to_image(2,read=False,write=True)
                    run(jac,sec)
                pressure[pressure_iters%2].use(4)
                state.bind_to_image(0,read=False,write=True)
                run(proj,sec)
                if frame>0 and nsub-1-step<=2*half:
                    index = step+2*half+1-nsub
                    state.use(0)
                    species.use(1)
                    expose['weight'].value = float(weights[index])
                    expose['first'].value = int(index==0)
                    run(expose,sec)
            if frame>0:
                packet.bind_to_image(3,read=False,write=True)
                run(pack,sec)
                raw = packet.read()
                queue.append(pool.submit(dump,out,frame,dims,raw))
                if len(queue)>2:
                    saved += queue.pop(0).result()
            if os.getenv('FLOW_REST'):
                ctx.finish();time.sleep(float(os.getenv('FLOW_REST')))
            if frame in (0,1,stop) or frame%5 == 0:
                ctx.finish()
                print(frame,round(time.perf_counter()-start,2),'s',
                      f'{saved/1048576:.2f} MiB',flush=True)
        saved += sum(item.result() for item in queue)
    print('Finished',stop,f'{saved/1048576:.2f} MiB',flush=True)
    ctx.release()


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=CACHE)
    p.add_argument('--draft',action='store_true')
    p.add_argument('--stop',type=int,default=96)
    p.add_argument('--sub',type=int)
    p.add_argument('--res',type=int,nargs=2)
    simulate(**vars(p.parse_args()))
