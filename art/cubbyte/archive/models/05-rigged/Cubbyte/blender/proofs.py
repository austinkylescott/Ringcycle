"""Assemble proofs without retouching. Run with Pillow installed."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import os
os.chdir(Path(__file__).resolve().parents[1])
v=Path('validation')
def sheet(path,files,w,n):
    canvas=Image.new('RGB',(n*w,((len(files)+n-1)//n)*(w+46)),'#111929')
    d=ImageDraw.Draw(canvas)
    font=ImageFont.truetype('arial.ttf',19)
    for i,(label,source) in enumerate(files):
        x=i%n*w;y=i//n*(w+46)
        im=Image.open(source).convert('RGB')
        if im.width!=w:im=im.resize((w,w),Image.Resampling.NEAREST if im.width<w else Image.Resampling.LANCZOS)
        canvas.paste(im,(x,y+46))
        d.text((x+16,y+11),label,font=font,fill='white')
    canvas.save(v/path)
files=[('Official illustration  /  v2',next(Path('references/official-art').glob('*.png'))),('PS1 concept  /  v2',next(Path('references/ps1-concept').glob('*.png'))),('Blender  /  05',v/'comparisons/Concept.png')]
sheet('comparisons/Triptych.png',files,1254,3)
sheet('comparisons/Direct.png',files[1:],1254,2)
sheet('Atlases.png',[(n,Path('blender/textures')/(n+'.png')) for n in ['Older','Younger']],512,2)
for folder,out in [('articulation','Poses'),('a-pose','Views')]:
    sheet(out+'.png',[(f.stem,f) for f in sorted((v/folder).glob('*.png'))],360,4)

