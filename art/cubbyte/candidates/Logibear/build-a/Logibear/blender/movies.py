import bpy,runpy,hashlib
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
P=Path(bpy.data.filepath).parents[1]
assert P.name=='Logibear'
repo=next(d for d in P.parents if (d/'project.godot').exists())
tool=lambda n:runpy.run_path(str(repo/'scripts'/('character_'+n+'.py')))
lock=tool('lock')
L=P/'validation/locks'
S=bpy.context.scene
O=bpy.data.objects
assert hashlib.sha256((P/'blender/textures/Logibear.png').read_bytes()).hexdigest()=='411dae79c586e98604ec62596be30ca6bef5b6cf07ead3b0bb81da604bc62436'
import subprocess,numpy as np,shutil
v=tool('views')
out=P/'validation'
import sys
if '--motion-only' not in sys.argv:v['spin'](str(out/'Spin.mp4'),look='texture',frame=24)
ff=shutil.which('ffmpeg') or str(next((Path.home()/'AppData/Local/Microsoft/WinGet/Packages').glob('Gyan.FFmpeg*/**/ffmpeg.exe')))
cmd=[ff,'-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','960x720','-framerate','24','-i','-','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(out/'Motion.mp4')]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
    with v['Stage'](None,'texture',0) as stage:
        stage.centre=Vector((0,-.24,1.67))
        stage.orbit(24,8,5.54)
        original=[o for o in S.objects if o.type=='MESH' and not o.hide_render]
        for f in range(S.frame_end):
            S.frame_set(f)
            deps=bpy.context.evaluated_depsgraph_get()
            for obj,copy in zip(original,stage.made):
                ev=obj.evaluated_get(deps)
                coords=np.empty(3*len(ev.data.vertices),np.float32)
                ev.data.vertices.foreach_get('co',coords)
                copy.data.vertices.foreach_set('co',coords)
                copy.data.update()
            rgb=v['flat'](stage.shoot(960,720))
            proc.stdin.write(np.round(rgb.clip(0,1)*255).astype(np.uint8).tobytes())
    proc.stdin.close()
    assert proc.wait()==0
print('Movies finished')