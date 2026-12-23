"""Explicit HIP-only render path. Opt in to a single named GPU, never an iGPU or CPU.
For the default OptiX path leave SEV_HIP_NAME unset. No preferences are saved.
"""
import bpy as B,os
def enable(scene):
 name=os.environ['SEV_HIP_NAME'].strip().lower()
 assert name and not os.getenv('SEV_FORCE_CPU')
 settings=B.context.preferences.addons['cycles'].preferences
 settings.compute_device_type='HIP'
 settings.get_devices()
 settings.use_hiprt=os.getenv('SEV_HIP_RT','1')=='1'
 for d in settings.devices:
  d.use=(d.type=='HIP' and name in d.name.lower())
  if d.type=='HIP':print('HIP CANDIDATE',d.name,'selected',d.use,flush=True)
 selected=[d.name for d in settings.devices if d.use]
 if len(selected)!=1:raise RuntimeError('Expected one matching HIP device')
 scene.cycles.device='GPU'
 print('HIP READY',selected[0],'RT',settings.use_hiprt,flush=True)
