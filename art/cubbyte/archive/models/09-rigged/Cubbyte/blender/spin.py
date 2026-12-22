from pathlib import Path
source=Path(__file__).with_name('build.py').read_text(encoding='utf-8-sig')
exec(source.split('B.ops.wm.read_factory_settings')[0])
S=B.context.scene
exec('def link'+source.split('def link')[1].split('root=link')[0])
rigs=[B.data.objects[n] for n in ('Older','Younger')]
src=Path('blender/render.py').read_text(encoding='utf-8-sig')
if "--all" in sys.argv:
 labels="Rest Concept Illustration Left Right Up Down Raise Reach Flex Stride Crouch Guard Overhead".split()
 exec(src)
else:exec(src.split("render('comparisons/Concept'")[0]+src[src.index("if '--spin'"):])
