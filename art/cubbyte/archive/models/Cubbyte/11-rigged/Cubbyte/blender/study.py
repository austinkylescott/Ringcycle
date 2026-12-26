exec(Path('blender/studio.py').read_text());gpu(24)
out=sys.argv[sys.argv.index('--study')+1];light('concept')
concept(out+'/concept.png')
if '--normals' in sys.argv:flat(out+'/normal.png','normal');flat(out+'/albedo.png','albedo');sys.exit()
if '--quick' not in sys.argv:
 for k,b in enumerate('OY'):
  s=[1,.76][k];x=(-1,1)[k]*.711
  for n,a,e in [('front',0,0),('side',90,0),('q',-40,12),('back',150,12)]:
   ortho(f'{out}/{b}head_{n}.png',a=a,e=e,size=480,span=1.25*s,only=k,target=(x,0,1.45*s))
 for n,a,e in [('front',0,0),('q',35,15),('back',150,10)]:ortho(f'{out}/all_{n}.png',a=a,e=e,size=640,spin=True)
