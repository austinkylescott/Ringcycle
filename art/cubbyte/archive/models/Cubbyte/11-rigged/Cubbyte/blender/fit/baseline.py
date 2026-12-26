"""Version 10 under the candidate's solved camera and solved bone poses, to separate pose error from shape error.
Reads the delivered version 10 .blend and never saves it. blender -b -P blender/fit/baseline.py -- OUT_DIR"""
import bpy as B, sys, os, tempfile
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[2]); sys.path[:0] = [tempfile.gettempdir()+'/cubtools', os.path.abspath('blender')]; sys.dont_write_bytecode = True
out = os.path.abspath(sys.argv[sys.argv.index('--')+1])
v10 = next(p for p in (Path('../../../..')/d/'Cubbyte/10-rigged/Cubbyte/blender/Cubbyte.blend' for d in ('archive/models', 'current')) if p.is_file())
B.ops.wm.open_mainfile(filepath=str(v10.resolve()))
import geometry as G
exec(Path('blender/studio.py').read_text()); from mathutils import Quaternion as Q, Matrix
source = Path('blender/build.py').read_text(); exec('def solved'+source.split('def solved')[1].split('rigs=[]')[0])
S.frame_set(13)
for j, rig in enumerate(rigs):
    name = rig.name; rig.animation_data_clear(); solved()
gpu(32); light('concept'); concept(out+'/v10-matched.png'); light('v10'); concept(out+'/v10-matched-studio.png')
flat(out+'/v10-matched-normal.png', 'normal'); flat(out+'/v10-matched-albedo.png', 'albedo'); flat(out+'/v10-matched-clay.png', 'clay')
