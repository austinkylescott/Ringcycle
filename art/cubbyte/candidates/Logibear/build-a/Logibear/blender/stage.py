"""Run with Pillow and the Godot executable as argument."""
from pathlib import Path
from PIL import Image, ImageDraw
import subprocess,sys,tempfile
P=Path(__file__).resolve().parents[1]
repo=next(d for d in P.parents if (d/'project.godot').exists())
out=P/'validation'
poses='Rest Illustration Guard Stride Crouch ReachUp ReachForward HeadTurn'.split()
grid=Image.new('RGB',(4*272,2*280),'#202938')
with tempfile.TemporaryDirectory() as tmp:
    for i,name in enumerate(poses):
        folder=out if i==1 else Path(tmp)/name
        folder.mkdir(exist_ok=True)
        run=subprocess.run([sys.argv[1],'--path',str(repo),'res://scenes/tests/CharacterStage.tscn','--',str(P/'godot/Logibear.glb'),str(folder),str(i)],capture_output=True,text=True,check=True)
        assert 'STAGE OK' in run.stdout,run.stdout+run.stderr
        print(name,run.stdout.split('STAGE OK')[-1].strip())
        with Image.open(folder/'Stage-Game.png') as im:
            x,y=im.width//2,round(im.height*.41)
            grid.paste(im.crop((x-135,y-106,x+135,y+142)),(i%4*272,i//4*280))
        ImageDraw.Draw(grid).text((i%4*272+12,i//4*280+253),name,fill='white',font_size=16)
grid.save(out/'Stage-Poses.png')