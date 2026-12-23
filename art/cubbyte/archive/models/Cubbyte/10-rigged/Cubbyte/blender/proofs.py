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
    target=v/path
    temp=target.with_suffix('.tmp.png')
    canvas.save(temp)
    temp.replace(target)
files=[('Official illustration  /  v2',next(Path('references/official-art').glob('*.png'))),('PS1 concept  /  v2',next(Path('references/ps1-concept').glob('*.png'))),('Blender  /  10',v/'comparisons/Concept.png')]
sheet('comparisons/Triptych.png',files,1254,3)
sheet('comparisons/Direct.png',files[1:],1254,2)
sheet('Atlases.png',[(n,Path('blender/textures')/(n+'.png')) for n in ['Older','Younger']],512,2)
for folder,out in [('articulation','Poses'),('a-pose','Views')]:
    sheet(out+'.png',[(f.stem,f) for f in sorted((v/folder).glob('*.png'))],360,4)
previous = Path('../../../../archive/models/09-rigged/Cubbyte/validation/comparisons/Concept.png')
if previous.exists():
    proof = Image.new('RGB',(1725,966),'#111929')
    for i,(caption,path) in enumerate([('Blender  /  09',previous),files[1],files[2]]):
        ImageDraw.Draw(proof).text((575*i+18,11),caption,font=ImageFont.truetype('arial.ttf',20),fill='white')
        with Image.open(path) as im:
            proof.paste(im.crop((120,86,695,586)),(575*i,46))
            proof.paste(im.crop((656,314,1231,734)),(575*i,546))
    proof.save(v/'comparisons/Heads.tmp.png')
    (v/'comparisons/Heads.tmp.png').replace(v/'comparisons/Heads.png')
    paws=Image.new('RGB',(1140,556),'#111929')
    for i,(caption,path) in enumerate([('Blender  /  09',previous),files[1],files[2]]):
        ImageDraw.Draw(paws).text((380*i+16,11),caption,font=ImageFont.truetype('arial.ttf',20),fill='white')
        with Image.open(path) as im:
            paws.paste(im.crop((0,460,380,715)),(380*i,46))
            paws.paste(im.crop((874,610,1254,865)),(380*i,301))
    paws.save(v/'comparisons/Hands.png')
sheet('Hands.png',[(label,v/'articulation'/('Paw'+key+'.png')) for key,label in [('Curl','Older / curled fingers'),('Junior','Younger / curled fingers'),('Side','Reach / side'),('Palm','Reach / palm')]],480,2)
