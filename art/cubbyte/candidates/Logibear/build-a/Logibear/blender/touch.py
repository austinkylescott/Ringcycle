"""Paint across seams and restore the lines lost in the low-angle projection. Run with Pillow after build.py."""
from PIL import Image,ImageDraw
from pathlib import Path
from math import sin, cos, pi, exp, hypot
D=Path(__file__).parent/'textures'
if (D.parents[1]/'validation/locks/Shape.json').exists():raise RuntimeError('Shape locked')
base=Image.open(D/'Logibear.png').convert('RGB')
out=Image.new('RGBA',base.size)
ink=(30,16,39)
deep=(46,24,71)
vio=(79,53,114)
lav=(139,106,174)
white=(255,249,241)
shade=(195,159,190)
gold=(255,183,16)
shine=(255,244,125)
bronze=(160,73,3)
rim=(78,35,8)
S=4

def mix(a,b,t):
    t=max(0,min(1,t))
    return tuple(round(c+(d-c)*t) for c,d in zip(a,b))

def tile(x,y,w,h,paint):
    global im,d,box
    box=x,y,w,h
    im=Image.new('RGB',(w*S,h*S))
    p=im.load()
    for j in range(h*S):
        for i in range(w*S):
            p[i,j]=paint((i+.5)/S,(j+.5)/S)
    d=ImageDraw.Draw(im)

def put(blend=0):
    x,y,w,h=box
    img=im.resize((w,h),Image.Resampling.LANCZOS)
    if blend:
        img=Image.blend(img,base.crop((x,y,x+w,y+h)),blend)
    out.paste(img,(x,y))

def pts(path):
    return [(round(x*S),round(y*S)) for x,y in path]
def line(path,w,c):
    d.line(pts(path),fill=c,width=round(w*S),joint='curve')
def oval(x,y,a,b,c):
    d.ellipse(pts([(x-a,y-b),(x+a,y+b)]),fill=c)
def poly(path,c):
    d.polygon(pts(path),fill=c)
def circuit(path,w=2.3,edge=ink):
    line(path,w+1.6,edge)
    line(path,w,gold)
    line([(x-.33,y-.3) for x,y in path],.7,shine)
def node(x,y,a,c):
    for k,col in [(1,ink),(.84,gold),(.48,ink),(.32,c)]:
        oval(x,y,a*k,a*k,col)
    oval(x-.31*a,y-.54*a,.22*a,.11*a,white)
def glaze(x,y,w):
    a=x/w
    c=mix(bronze,gold,.65+.33*cos(2*pi*(a-.37)))
    return mix(c,shine,.9*exp(-((a-.37-.04*sin(y*.15))/.09)**2))
def roundcoat(x,y,w,h,dark):
    t=((x/w-.46)*1.6)**2+((y/h-.29)*1.14)**2
    c=mix(vio if dark else white,deep if dark else shade,t)
    return mix(c,lav if dark else white,.45*exp(-((x/w-.35)**2+(y/h-.28)**2)*24))
def cubic(a,b,c,d):
    return [tuple((1-t)**3*i+3*t*(1-t)**2*j+3*t*t*(1-t)*k+t**3*l for i,j,k,l in zip(a,b,c,d)) for t in (q/80 for q in range(81))]
def band(path,w):
    line(path,w+2,ink)
    line(path,w,bronze)
    line([(x-.35,y-.45) for x,y in path],w*.76,gold)
    line([(x-.9,y-.9) for x,y in path],max(.75,w*.21),shine)

# A ribbon has two long edges. Draw filled strips between them so the shine
# follows each bend instead of stair-stepping along a repeated brush stroke.
def ribbon(path,widths):
    halves=[]
    for i,(x,y) in enumerate(path):
        a,b=path[max(i-1,0)],path[min(i+1,len(path)-1)]
        dx,dy=b[0]-a[0],b[1]-a[1]
        q=hypot(dx,dy) or 1
        halves.append((x,y,dy/q,-dx/q,widths(i/(len(path)-1))*.5))
    def strip(a,b,col):
        def edge(s):
            return [(x+nx*r*s,y+ny*r*s) for x,y,nx,ny,r in halves]
        poly(edge(a)+edge(b)[::-1],col)
    strip(-1.12,1.12,ink)
    strip(-1,1,(235,125,4))
    strip(-.83,.88,(255,178,5))
    strip(-.52,.65,(255,194,12))
    strip(-.39,-.15,(255,229,88))
def curve(*controls):
    return sum([cubic(*controls[i:i+4])[:-1] for i in range(0,len(controls)-1,3)],[])+[controls[-1]]
def crossing(y,path):
    return min(path,key=lambda p:abs(p[1]-y))[0]
def lower(x):
    return 65-.013*(x-62)**2
def fur(x,y,w,dark):
    t=abs((x/w-.5)*1.8)**2
    h=exp(-((y-77)/14)**2)
    c=mix((82,54,117) if dark else white,(32,17,53) if dark else (167,126,179),.66*t+.68*h)
    if not dark and y>66:
        c=mix(c,(190,154,191),((y-66)/13)**1.6)
    return c
def roll(c,y,h):
    c=mix(c,(25,12,44),.91*exp(-((y-h+2.5)/2.5)**2))
    c=mix(c,(208,177,241),.97*exp(-((y-h)/1.35)**2))
    return mix(c,(41,23,68),.81*exp(-((y-h-5)/3.4)**2))
s=curve((48,-3),(78,14),(81,24),(55,34),(25,44),(37,56),(56,65),(65,70),(69.5,74),(69.5,84))
edges=[crossing(j/S,s) for j in range(80*S)]
def front(x,y):
    split=edges[int(y*S)]
    right=x<split
    dark=y<53-.006*(x-6)**2 if right else y>lower(x)
    c=fur(x,y,112,dark)
    if dark and right:
        c=roll(c,y,18.6-.31*(x-38)+.01*(x-38)**2)
        c=roll(c,y,35-.36*(x-42)+.002*(x-42)**2)
    if not right:
        if dark:c=roll(c,y,lower(x)+2)
        else:c=mix(c,(174,124,177),.73*exp(-((y-lower(x))/7)**2))
    if not dark:
        c=mix(c,(155,113,174),.83*exp(-((x-92)/10)**2-((y-14)/10)**2))
    c=mix(c,(21,10,42) if dark else (139,101,149),.86*exp(-((x-56)/24)**2-((y-13)/4.35)**2))
    c=mix(c,(63,29,80),.68*exp(-((x-56)/13)**2-((y-80)/6)**2))
    return c
tile(0,0,112,80,front)
poly([(26,41),(35,37.5),(43,34.5),(36,38.4)],(231,205,255))
poly([(26,23),(34,19.5),(41,17.5),(35,20.5)],(226,202,255))
circuit([(36,0),(39,11),(44,11),(44,18),(51,16),(52,20),(58,19),(59,33)],2.75)
node(58.5,24,4.1,vio)
circuit([(57,46),(65,42),(68,42),(68,36),(78,37),(78,42),(92,46)],1.93)
node(57,46,4.25,white)
circuit([(35,43),(32,54),(34,61),(30,64),(31.5,81)],2.15)
node(30,71,4,white)
circuit([(80.5,81),(82,73),(88,73),(88,67),(93,67),(94,62)],1.9)
ribbon(curve((-4,53),(14,54),(24,49),(39,45)),lambda t:6+8*t*t)
ribbon(s,lambda t:4.75+7.25*exp(-((t-.215)/.14)**2)+9*exp(-((t-.549)/.105)**2))
put()
back=curve((20,-4),(29,11),(39,24),(23,39),(8,53),(11,58),(15,68),(17.5,73),(17.5,77),(17.5,84))
spine=[crossing(j/S,back) for j in range(80*S)]
def backcoat(x,y):
    right=x>spine[int(y*S)]
    h=53-.022*(48-x)**2 if right else 32.5+.032*x**2
    dark=y<h if right else y>h
    c=fur(x,y,48,dark)
    c=mix(c,(99,57,121),.74*exp(-((x-24)/4.5)**2-((y-74)/5)**2))
    if not right and dark:c=roll(c,y,h+2)
    if not right and not dark:c=mix(c,(174,124,177),.73*exp(-((y-h)/7)**2))
    return c
tile(112,0,72,66,lambda x,y:backcoat(x/1.5,y*80/66))
def widen(path):
    return [(x*1.5,y*66/80) for x,y in path]
ribbon(widen(curve((50,53),(39,54),(30,48),(22,39))),lambda t:4.8)
ribbon(widen(back),lambda t:3.65+4.5*sin(t*pi))
put()

# Skull, cheeks, crown and hook. The eyes are traced as a narrow illuminated slit.
tile(0,80,88,48,lambda x,y:roundcoat(x,y,88,48,x<44))
poly([(19,11),(24,7),(34,6),(26,8)],lav)
poly([(22,9),(26,7),(31,6),(26,7.8)],white)
hook=cubic((44,0),(44,7),(54,14),(43,24))+cubic((43,24),(40,30),(45,37),(47,50))
for x,y in hook:
    if y<24:line([(43,y),(x,y)],1,vio)
band(hook,5.7)
for side in (-1,1):
    def eye(points):return [(44+side*x,y) for x,y in points]
    circuit(eye([(35,26),(29,29),(31,35),(23,33),(24,39),(15,37),(13,48)]),3.47)
# Lids in final atlas pixels. Each column has an upper edge, a lower edge
# and a subpixel falloff into the surrounding coat. One bright lemon glint.
frames=[]
for frame in range(4):
    img=im.crop((17*S,12*S,71*S,36*S)).resize((64,16),Image.Resampling.LANCZOS)
    for i in range(21):
        t=i/20
        q=max(0,4*t*(1-t))**(1.55 if frame!=3 else 1)
        midline=6.77+(3 if frame==1 else .83)*(t-.5)
        top=midline-(.17 if frame==1 else 1.0)*q-.075
        bot=midline+1.48*q+.07
        if frame==2:top=midline+.24*q
        for j in range(3,12):
            for x in (i+3,60-i):
                coat=img.getpixel((x,j))
                if frame==3:
                    dist=abs(j+.5-(midline+.89*q))
                    weight=min(1,1.37-dist)*min(1,.48+q*4)
                    col=mix(coat,ink,weight)
                else:
                    z=j+.5
                    light=min(z-top,bot-z)
                    distance=min(z-top+(1.35 if frame==2 else 1.07),bot-z+.72)
                    lid=mix(coat,ink,min(1,(distance+.56)/.97)*(.63+.37*min(1,q*3)))
                    yellow=(255,234,2)
                    if i==9 and j==(7 if frame==1 else 6) and frame!=2:yellow=(255,255,159)
                    col=mix(lid,yellow,max((light+.46)/.84,.64 if i in (0,20) and j==int(midline) else 0))
                img.putpixel((x,j),col)
    frames.append(img)
put()
tile(88,80,32,48,lambda x,y:roundcoat(x,y,32,48,x>16))
ribbon([(16,-1),(16,50)],lambda t:4.2)
put()
def muzzle(x,y):
    d=hypot((x-16)/16,(y-13)/13)
    side=abs(x-16)/16
    falloff=max(0,(y-12)/13)*.74+max(0,(d-.79)/.21)*.55
    return mix((255,251,244),(171,137,174),falloff)
tile(120,80,32,26,muzzle)
line([(16,8),(16,12.25)],1.35,ink)
poly([(x,12.05+.029*(x-16)**2+j) for j,seq in [(-.92,range(8,25)),(.92,range(24,7,-1))] for x in seq],ink)
poly([(11,6.8),(12,5.7),(20,5.7),(21,6.8),(16,9.5)],ink)
poly([(12,6.4),(16,5.8),(20,6.4),(16,8.75)],gold)
line([(13,6.7),(15,6.7)],.5,shine)
put()
for dark in (False,True):
    for back in (False,True):
        w=16 if back else 32
        tile((224 if back else 160)+w*dark,92,w,w,lambda x,y:roundcoat(x,y,w,w,dark))
        a=w/2
        hx=a+(-.135 if not dark else .135)*a
        hy=a*1.12
        if not back:
            s=-1 if dark else 1
            circuit([(16+3*s,0),(16+s,7),(16+7*s,7),(16+7*s,14),(16+15*s,14)],2.45,deep)
            circuit([(16+s,7),(hx,hy-4)],2.25,deep)
        if back:
            put()
            continue
        for cx,cy,radius in [(a,a,.997*a),(hx,hy,.395*a)]:
            for extra,col in [(.065,ink),(0,gold)]:
                r=radius+extra*a
                d.ellipse(pts([(cx-r,cy-r),(cx+r,cy+r)]),outline=col,width=round(S*a*(.118+2*extra)))
        put()
def legcoat(x,y,dark):
    upper=(39,22,65) if dark else (190,154,191)
    return mix(upper,lav if dark else white,.87*exp(-((y-11)/6)**2-((x-21)/9)**2))
tile(120,106,40,22,lambda x,y:legcoat(x,y,True) if x>9.4 else gold)
ribbon([(9.4,-2),(9.4,5),(14,23)],lambda t:5.2)
circuit([(21.3,0),(21.3,23)],1.85)
put()
tile(112,66,40,14,lambda x,y:legcoat(x,y*1.62,True) if x>9.4 else gold)
ribbon([(9.4,-2),(9.4,3),(14,14)],lambda t:5.15)
put()
tile(224,116,32,12,lambda x,y:legcoat(x,y*2,False))
circuit([(16,0),(16,13)],1.65)
put()
# A narrow planar continuation underneath the torso, shared by both rims.
tile(160,124,64,4,lambda x,y:(45,23,65) if x>42.6 else mix((190,154,191),(106,70,137),.86*exp(-((x-32)/9)**2)))
ribbon([(42.6,-2),(42.6,6)],lambda t:3.95)
for x in (12.6,51.4):
    line([(x,0),(x,1.35)],2.8,ink)
    line([(x,0),(x,1.35)],1.7,gold)
put()
# Keep the baked highlights on the jewels, seals and turned metal.
def amber(x,y):
    r=hypot(x-12,y-12)
    if r>11.25:return rim
    if r>8.98:return glaze(x,y,24)
    if r>7.46:return (48,18,20)
    warm=mix((194,48,0),(255,149,0),max(0,1-r/7.2)*2.1)
    return mix(warm,(255,249,67),exp(-((x-12.5)/5.0)**2-((y-15)/3.8)**2))
tile(160,66,24,24,amber)
oval(9,8.5,2.28,1.64,white)
put()
for x in (184,):
    tile(x,66,24,24,lambda u,v:glaze(u,v,24))
    for rad,c in [(11.8,rim),(11.1,gold),(8.35,ink),(7.2,(255,150,12) if x==160 else (146,90,226)),(6.6,(255,216,5) if x==160 else (200,161,255))]:
        oval(12,12,rad,rad,c)
    oval(13,15,5,4,shine if x==160 else (242,224,255))
    oval(9,8,2.8,1.8,white)
    put(.07)
def metal(x,y,w):
    if y>=55:
        return mix((157,64,9),(15,9,21),1-exp(-(y-55)/2.18))
    a=x/w
    lit=.39+.038*sin(y*.16)
    c=mix((156,58,1),(255,192,9),.51+.45*cos(2*pi*(a-lit))+.12*cos(y*.31))
    c=mix(c,(255,237,94),exp(-((a-lit)/.115)**2))
    return mix(c,(255,255,218),exp(-((a-lit+.035)/.032)**2)*(.62+.35*cos(y*.22)))
for w,left in [(64,160),(32,224)]:
    tile(left,0,w,66,lambda x,y:metal(x,y,w))
    for y in (1,10,44,54):
        line([(0,y),(w,y)],1.9,rim)
        line([(0,y+1),(w,y+1)],1,shine if y<53 else bronze)
    if left==160:
        circuit([(0,27),(12,27),(12,22.5),(51,22.5),(51,27),(64,27)],2.4,rim)
        circuit([(30,0),(30,23)],2.4,rim)
        for dx,dy,col in [(8.65,5.7,rim),(7.35,4.85,gold),(4.3,2.96,rim),(3.0,2.03,(255,192,12))]:
            oval(30,16.6,dx,dy,col)

        circuit([(41,0),(41,7),(49,7),(49,15),(57,15),(57,22),(64,22)],2.6,rim)
        # Seats from check_clearance.py in the uncompressed cuff tile.
        for seat in [[(16.9,24.3),(19.4,28.9),(16.7,31.5),(17.2,34.6),(20.3,36.8),(23.1,34.2),(22.9,31.5)],
                     [(29,24.3),(30.6,28.9),(28.5,31.5),(28.4,34.6),(32.5,36.8),(35.3,34.2),(34.9,31.5)],
                     [(41.7,24.3),(42.7,28.9),(40.5,31.5),(40.6,34.6),(43.9,36.8),(47.1,34.2),(46.7,31.5)]]:
            line(seat+[seat[0]],1.39,(102,40,1))
    else:
        circuit([(0,27),(32,27)],2.4,rim)
    im=im.resize(((54 if w==64 else 18)*S,66*S),Image.Resampling.LANCZOS)
    box=(184 if w==64 else 238,0,54 if w==64 else 18,66)
    put()
tile(224,80,12,12,lambda x,y:mix((184,68,1),gold,1.1-.56*((x-6)/6)**2-.76*max(0,(y-7)/5)))
line([(1.4,.3),(3.3,4.3),(.55,7),(1.5,9.8),(6.6,11.5),(11.35,9.3),(11,7),(1.4,.3)],1.12,(95,34,1))
poly([(2,1.4),(5,5.6),(7.6,7.9),(4,8)],(255,206,11))
oval(5.45,7.4,2.13,1.71,(255,237,80))
put()
tile(208,66,28,14,lambda x,y:mix(metal(x,y,28),bronze,.37*(y/14)**2))
for y in (1,12):
    line([(0,y),(28,y)],1.1,rim)
    line([(0,y+1),(28,y+1)],.8,shine)
put()
def rail(x,y):
    c=mix((255,168,3),(159,58,0),y/7)
    flash=exp(-((x-6)/6.9)**2)+.66*exp(-((x-26)/4.6)**2)
    return mix(c,(255,216,55),.87*flash*exp(-((y-2)/1.9)**2))
tile(224,108,32,8,rail)
line([(0,5),(32,5)],.7,(134,51,1))
put()
tile(152,80,8,10,lambda x,y:mix((255,254,249),(106,67,124),.89*(y/10)**1.6+.32*((x-4)/4)**2))
put()
# The compressed underside in the illustration unfolds into a square stamp.
seal=Image.new('RGB',(20,20),(31,15,16))
bars=ImageDraw.Draw(seal)
for rect in [(9,1,10,11),(4,3,7,4),(12,3,15,4),(4,4,5,9),(14,4,15,9),
             (5,6,14,6),(4,8,15,9),(4,11,15,12),(4,12,5,16),(14,12,15,16),
             (7,14,12,14),(5,16,8,16),(11,16,14,16)]:
    bars.rectangle(rect,fill=(238,71,34))
out.paste(seal,(236,66))
import runpy
packed=out.copy()
packed.paste((0,0,0,0),(0,80,236,128))
packed.paste((0,0,0,0),(236,86,256,128))
packed.paste((0,0,0,0),(112,66,256,128))
for (x,y,w,h),(a,b,c,e) in runpy.run_path(str(D.parent/'layout.py'))['tiles']:
    block=out.crop((x,y,x+w,y+h))
    if x==0 and w==88:block=block.crop((4,0,84,h))
    packed.paste(block.resize((c,e),Image.Resampling.LANCZOS),(a,b))
for i,frame in enumerate(frames):
    packed.paste(frame,(64*i,112))
packed.save(D/'Touch.png')
