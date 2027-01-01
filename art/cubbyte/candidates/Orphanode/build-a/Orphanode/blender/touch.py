"""Pixel corrections for the oblique face, bolt and concealed surfaces."""
from pathlib import Path
from PIL import Image,ImageDraw
from math import hypot,sin,cos
D=Path(__file__).parent/'textures'
im=Image.new('RGBA',(256,128))
def g(c):
    v=max(0,min(255,round(c)))
    return (v,v,v,255)
def fill(x,y,w,h,fn):
    for j in range(h):
        for i in range(w):
            im.putpixel((x+i,y+j),g(fn(i,j)))
def poly(p,c):
    ImageDraw.Draw(im).polygon(p,g(c))
def line(p,c,w=1):
    ImageDraw.Draw(im).line(p,g(c),w)

fill(0,0,64,28,lambda x,y:163-68*(abs(x-31.5)/31.5)**3-76*max(0,(12-y)/12)**2-22*(y/28)**3)

# Each row runs from the nose outwards. The lid cuts the top of the pupil.
eye=[
'                       ##',
'                     ####',
'                    #####',
'                  #######',
'                 ####gg##',
'               ####gggg##',
'              ####pgWgg##',
'             ####pppggg##',
'           #####ppppggg##',
'          #####pppppggg##',
'         ####gWWpppgggg##',
'       #####wgWWpppggg##',
'      #####w#ggpppgggg##',
'    ######ww#gggggggg##',
'  #######wwww#ggggggg##',
' ##########www#ggggg##',
'#####################',
'           ########',
'              ###']

for s in (-1,1):
    for j,row in enumerate(eye):
        for i,c in enumerate(row):
            if c==' ':continue
            u=i+2
            x=32+u if s>0 else 31-u
            tone={'#':7,'p':0,'W':255,'w':239,'g':170+(j-4)*4}[c]
            im.putpixel((x,8+j),g(tone))
fill(0,28,56,32,lambda x,y:255-38*((x-28)/28)**4-91*(y/32)**4)
poly([(19,36),(22,34),(32,34),(36,36),(36,40),(31,43),(28,46),(25,46),(22,43),(19,41)],4)
line([(22,37),(26,36),(32,37),(34,38)],97,2)
line([(23,37),(25,36)],255,2)
line([(27,45),(27,48)],30)
line([(16,53),(24,53),(30,52),(35,50),(39,47)],42)
poly([(30,52),(34,49),(38,44),(40,42),(43,42),(46,46),(46,50),(45,51),(40,50),(36,50)],8)
fill(56,28,24,24,lambda x,y:9 if hypot(x-11.5,y-12.5)<6.6 else 200-2.6*y-28*((x-11)/12)**2)
fill(56,52,23,8,lambda x,y:133+y*4-x)
fill(0,76,35,14,lambda x,y:177+4*y-69*(x/35)**2)
fill(0,90,34,35,lambda x,y:100+76*max(0,1-((x-16)/18)**2-((y-17)/20)**2)**.8)
# Two gaps between the three finger claws and a shorter thumb fold.
for x in (11,22,31):
    line([(x,124),(x,102)],46)
fill(36,76,16,18,lambda x,y:251-75*(x/15)**2-72*max(0,1-y/3))


# The hood back is plain cloth. Fade out the hatching that crosses its side.
fill(80,52,48,24,lambda x,y:54+9*cos(x*.24+.51*y/24)-9*sin(x*.13+y*.19))
fill(80,28,48,12,lambda x,y:12+10*y/12)
fill(80,40,48,12,lambda x,y:48+33*sin(x*.18+.2)**2+12*cos(y*.21))
# Two soft diagonal folds converge at the clasp.
def collar(x,y):
    u=min(1,max(0,(47-x)/29))
    if x<11:return 62-6*cos(x*.57)
    v=(y-16+u*11)/(7+5*u)
    return 62+(23*cos(5.2*v)+7*sin(2*v))*min(1,(x-10)/8)
fill(80,103,48,25,collar)
fill(128,90,76,38,lambda x,y:64-8*cos(x*.082+y*.012)-y*.12)
# Don't fill the losses in the torn edge
for y in range(109,128):
    for x in range(128,204):im.putpixel((x,y),(0,0,0,0))

# Cylindrical fur highlight strips, with darker undersides, an occluded
# crease at each end of a limb, and a softer light patch at each joint.
def fur(x,y,w,h,light,tip,shade=29):
    def tone(i,j):
        v=j/(h-1)
        u=i/(w-1)
        if x in (170,186,241) and u>.38:
            rear=max(0,cos((1-u)*2.53))**1.2
            return 49+rear*(63+45*sin(v*3.14159))
        return shade+(light-shade)*max(0,cos(u*3.07))**1.36*(.26+.74*sin(v*3.14159)**1.27)-tip*v**4+14*sin(3.14*u)
    fill(x,y,w,h,tone)
fur(170,52,16,24,149,12)
fur(186,52,19,24,172,14)
fur(205,52,18,26,153,13)
fur(223,52,18,24,162,19)
fur(241,52,15,24,132,7)
fur(53,76,26,27,154,21,48)
fill(128,52,30,38,lambda x,y:31+157*max(0,1-((y-21)/16)**2-(x/14)**2)**.78+14*x/29)
fill(0,60,64,16,lambda x,y:141-68*(abs(x-31.5)/31.5)**3-76*y/15)

fill(34,103,46,25,lambda x,y:54+9*cos((x-22)*.36+sin(y*.25))-11*(y/24)**2)
fill(80,76,16,22,lambda x,y:138-31*sin(x*.42)**2-21*y/21)
fill(96,76,12,16,lambda x,y:89+69*cos(x*.14)**2+10*sin(y*.21))
fill(205,79,34,11,lambda x,y:147-y*4-9*cos(x*.56))
for x in (216,227,236):
    line([(x,79),(x,89)],46)
# Blade runs down the tile. Width runs from the spine to the cutting edge.
def steel(x,y):
    t=x/93
    u=y/23
    if t<.025:return 76
    if t<.61:return 197+47*sin(t*3.8)+21*cos(10*u)-11*u
    if t<.66:return 77
    return 119+202*(t-.66)+19*sin(u*5)
fill(128,28,94,24,steel)
fill(158,66,11,15,lambda x,y:87+22*cos(y*.4))
fill(222,28,12,24,lambda x,y:[8,11,18,23,34,47,84,142,51,29,14,7][x])
fill(108,76,20,26,lambda x,y:255)
im.save(D/'Touch.png')
