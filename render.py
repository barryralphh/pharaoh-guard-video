import bpy, sys, math, random, argparse, json
from mathutils import Vector
ap=argparse.ArgumentParser()
for a,d in (("scene",0),("seconds",6.0),("fps",24),("width",960),("height",540),("samples",16),("still",-1.0)):
    ap.add_argument("--"+a,type=type(d),default=d)
ap.add_argument("--out",default="out")
A=ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
random.seed(100+A.scene)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
N=max(2,int(round(A.seconds*A.fps)))

MATS={}
def mat(c,emit=0.0,metal=0.0,rough=0.8):
    k=(c,emit,metal,rough)
    if k not in MATS:
        m=bpy.data.materials.new("m");m.use_nodes=True
        b=m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value=(*c,1)
        b.inputs["Metallic"].default_value=metal
        b.inputs["Roughness"].default_value=rough
        if emit:
            b.inputs["Emission Color"].default_value=(*c,1)
            b.inputs["Emission Strength"].default_value=emit
        MATS[k]=m
    return MATS[k]
SAND=(.55,.34,.14);STONE=(.22,.15,.09);DARK=(.03,.025,.02);GOLD=(1,.62,.12);SKIN=(.45,.22,.11)
LINEN=(.62,.55,.40);WHITE=(.8,.76,.66);BLUE=(.02,.09,.4);RED=(.4,.02,.015);FIRE=(1,.28,.02);TEAL=(.02,.8,.75)

def cube_mesh():
    v=[(x,y,z) for x in(-.5,.5) for y in(-.5,.5) for z in(-.5,.5)]
    f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    return v,f
def cone_mesh(n,top):
    v=[];f=[]
    for r,z in((.5,-.5),(.5*top,.5)):
        v+=[(r*math.cos(2*math.pi*i/n+math.pi/n),r*math.sin(2*math.pi*i/n+math.pi/n),z) for i in range(n)]
    for i in range(n): f.append((i,(i+1)%n,(i+1)%n+n,i+n))
    f.append(tuple(range(n-1,-1,-1)));f.append(tuple(range(n,2*n)))
    return v,f
def obj(vf,loc,size,c,parent=None,rot=(0,0,0),bevel=0.0,**kw):
    me=bpy.data.meshes.new("x")
    me.from_pydata([(x*size[0],y*size[1],z*size[2]) for x,y,z in vf[0]],[],vf[1]);me.update()
    me.materials.append(mat(c,**kw))
    o=bpy.data.objects.new("x",me);S.collection.objects.link(o)
    o.location=loc;o.rotation_euler=rot;o.parent=parent
    if bevel:
        m=o.modifiers.new("b","BEVEL");m.width=bevel;m.segments=2
    return o
def box(loc,size,c,**kw): return obj(cube_mesh(),loc,size,c,**kw)
def cyl(loc,size,c,n=20,top=1.0,**kw): return obj(cone_mesh(n,top),loc,size,c,**kw)
def ball(loc,size,c,**kw):
    v=[];f=[];a,b=16,10
    for j in range(b+1):
        t=math.pi*j/b
        v+=[(.5*math.sin(t)*math.cos(2*math.pi*i/a),.5*math.sin(t)*math.sin(2*math.pi*i/a),-.5*math.cos(t)) for i in range(a)]
    for j in range(b):
        for i in range(a): f.append((j*a+i,j*a+(i+1)%a,(j+1)*a+(i+1)%a,(j+1)*a+i))
    o=obj((v,f),loc,size,c,**kw)
    for p in o.data.polygons:p.use_smooth=True
    return o
def empty(loc,parent=None):
    o=bpy.data.objects.new("e",None);S.collection.objects.link(o);o.location=loc;o.parent=parent;return o
def light(kind,loc,energy,color,size=.3,rot=(0,0,0)):
    l=bpy.data.lights.new("l",kind);l.energy=energy;l.color=color
    if kind=="AREA":l.size=size
    if kind=="POINT":l.shadow_soft_size=size
    o=bpy.data.objects.new("l",l);S.collection.objects.link(o);o.location=loc;o.rotation_euler=rot;return o
def world(c,s=1.0):
    w=bpy.data.worlds.new("w");S.world=w;w.use_nodes=True
    bg=w.node_tree.nodes["Background"];bg.inputs[0].default_value=(*c,1);bg.inputs[1].default_value=s

UPD=[]  # per-frame callbacks f(t seconds)
def anim(fn): UPD.append(fn)

class Person:
    def __init__(s,loc,kind="guard",face=0.0,scale=1.0):
        body={"guard":SKIN,"thief":(.09,.05,.03),"mummy":LINEN,"pharaoh":SKIN}[kind]
        cloth={"guard":WHITE,"thief":RED if random.random()<.5 else (.03,.08,.05),"mummy":LINEN,"pharaoh":WHITE}[kind]
        s.root=r=empty(loc);r.rotation_euler.z=face;r.scale=(scale,)*3
        s.hips=[];s.arms=[]
        for x in(-.17,.17):
            h=empty((x,0,.95),r);s.hips.append(h)
            box((0,0,-.45),(.22,.24,.9),body,parent=h,bevel=.07)
            box((0,-.06,-.9),(.24,.38,.12),DARK if kind!="mummy" else LINEN,parent=h,bevel=.04)
        box((0,0,1.02),(.62,.36,.34),cloth,parent=r,bevel=.08)
        box((0,0,1.45),(.66,.34,.62),body if kind in("guard","pharaoh") else cloth,parent=r,bevel=.12)
        for x in(-.45,.45):
            sh=empty((x,0,1.68),r);s.arms.append(sh)
            box((0,0,-.36),(.18,.2,.76),body,parent=sh,bevel=.07)
            ball((0,0,-.76),(.2,.2,.2),body,parent=sh)
        ball((0,0,2.05),(.48,.46,.52),body,parent=r)
        eye=TEAL if kind=="mummy" else DARK
        for x in(-.1,.1): ball((x,-.215,2.08),(.075,.05,.06),eye,parent=r,emit=12 if kind=="mummy" else 0)
        if kind in("guard","pharaoh"):
            box((0,.05,2.27),(.58,.5,.2),GOLD,parent=r,metal=1,rough=.3,bevel=.08)
            for x in(-.31,.31):
                box((x,.05,1.95),(.12,.34,.56),GOLD,parent=r,metal=1,rough=.35,bevel=.03)
                for i in range(3): box((x,-.125,1.82+i*.13),(.125,.02,.05),BLUE,parent=r)
            cyl((0,0,1.73),(.72,.46,.12),GOLD,parent=r,metal=1,rough=.3)
            box((0,-.19,1.0),(.18,.03,.45),BLUE if kind=="guard" else GOLD,parent=r)
        if kind=="guard":
            cyl((0,0,-.45),(.07,.07,2.6),STONE,parent=s.arms[1])
            cyl((0,0,.95),(.2,.06,.35),GOLD,n=4,top=0,parent=s.arms[1],metal=1,rough=.25)
        if kind=="pharaoh": cyl((0,0,2.62),(.36,.36,.6),GOLD,top=.5,parent=r,metal=1,rough=.3)
        if kind=="thief":
            cyl((0,.02,2.27),(.56,.56,.26),cloth,top=.6,parent=r)
            box((0,-.19,1.94),(.42,.1,.18),cloth,parent=r,bevel=.03)
        if kind=="mummy":
            for i in range(11):
                z=.2+i*.17
                box((0,0,z),(.68 if z>1 else .63,.385,.035),WHITE,parent=r,rot=(0,random.uniform(-.12,.12),0))
    def walk(s,t,speed=1.0,amp=.6):
        a=math.sin(t*6*speed)*amp
        s.hips[0].rotation_euler.x=a;s.hips[1].rotation_euler.x=-a
        s.arms[0].rotation_euler.x=-a*.7;s.arms[1].rotation_euler.x=a*.35

def flame(p,s=1.0,power=60):
    fs=[cyl((p[0],p[1],p[2]+.18*s),(.26*s,.26*s,.5*s),FIRE,n=7,top=0,emit=9),
        cyl((p[0],p[1],p[2]+.12*s),(.14*s,.14*s,.3*s),(1,.75,.15),n=7,top=0,emit=18)]
    l=light("POINT",(p[0],p[1]-.25,p[2]+.3),power,(1,.42,.12),.2)
    ph=random.random()*9
    def f(t):
        k=1+.18*math.sin(t*17+ph)+.1*math.sin(t*31+ph*2)
        for o in fs:o.scale=(1,1,k);o.rotation_euler.z=t*3
        l.data.energy=power*k
    anim(f);return fs,l
def torch(x,y,z=2.6,power=90):
    cyl((x,y,z-.3),(.12,.12,.6),STONE);cyl((x,y,z+.02),(.3,.3,.14),GOLD,metal=1,rough=.4)
    flame((x,y,z+.05),1,power)

def hall(width=12,depth=26):
    world((.008,.006,.012),1)
    for ix in range(-int(width/2),int(width/2),2):
        for iy in range(-8,depth,2):
            k=random.uniform(.75,1.15)
            box((ix+1,iy+1,-.1),(1.96,1.96,.2),(round(.2*k,3),round(.135*k,3),round(.08*k,3)),bevel=.03)
    for side in(-1,1):
        box((side*(width/2+.5),depth/2-4,3.5),(1,depth+8,8),STONE)
        for y in range(2,depth,5):
            x=side*(width/2-1.1)
            cyl((x,y,3),(1.1,1.1,6),SAND,n=16,bevel=.02)
            for z,w in((.25,1.6),(5.6,1.5),(6,1.8)): box((x,y,z),(w,w,.4),STONE,bevel=.05)
            for z in(1.3,4.6): cyl((x,y,z),(1.16,1.16,.18),GOLD,n=16,metal=1,rough=.45)
            torch(x-side*.75,y-.3,2.7,70)
    box((0,depth,3.5),(width+2,1,8),STONE)
    for i in range(70):  # wall glyphs
        box((random.uniform(-width/2+1,width/2-1),depth-.55,random.uniform(1,5.5)),(random.choice((.12,.3)),.08,random.uniform(.15,.45)),GOLD,metal=1,rough=.5)
    light("AREA",(0,2,6.5),90,(.35,.45,1),6)

def anubis(y=12,s=1.0,eyes=True):
    r=empty((0,y,0));r.scale=(s,)*3
    box((0,0,.4),(3,2,.8),SAND,parent=r,bevel=.08)
    for x in(-.4,.4): box((x,0,1.7),(.55,.6,1.9),DARK,parent=r,bevel=.15,rough=.35)
    box((0,0,2.75),(1.5,.8,.6),GOLD,parent=r,metal=1,rough=.35,bevel=.1)
    box((0,0,3.65),(1.5,.75,1.3),DARK,parent=r,bevel=.3,rough=.35)
    for x in(-.95,.95): box((x,0,3.4),(.35,.4,1.8),DARK,parent=r,bevel=.12,rough=.35)
    cyl((0,0,4.32),(1.7,1.0,.25),GOLD,parent=r,metal=1,rough=.3)
    box((0,0,4.95),(.9,.8,1.0),DARK,parent=r,bevel=.25,rough=.35)
    box((0,-.65,4.75),(.45,.9,.35),DARK,parent=r,bevel=.14,rough=.35)
    for x in(-.3,.3):
        cyl((x,0,5.9),(.35,.25,1.2),DARK,n=4,top=0,parent=r)
        box((x*1.55,.05,4.75),(.22,.5,1.0),GOLD,parent=r,metal=1,rough=.4)
    for x in(-.22,.22): ball((x,-.42,5.1),(.2,.1,.12),TEAL,parent=r,emit=25 if eyes else 0)
    cyl((1.35,-.2,3),(.12,.12,4.4),GOLD,parent=r,metal=1,rough=.3)
    l=light("POINT",(0,y-1.2*s,5*s),40,(.1,.9,.85),.4)
    anim(lambda t:setattr(l.data,"energy",30+70*max(0,math.sin(t*1.6))))

def coins(cx,cy,n,rad,h):
    proto=cyl((cx,cy,.05),(.22,.22,.04),GOLD,n=12,metal=1,rough=.22)
    for i in range(n):
        r=rad*math.sqrt(random.random());a=random.random()*6.283
        o=proto.copy();S.collection.objects.link(o)
        o.location=(cx+r*math.cos(a),cy+r*math.sin(a),max(.03,h*(1-r/rad)*random.uniform(.8,1.05)))
        o.rotation_euler=(random.uniform(-.6,.6),random.uniform(-.6,.6),0)
    cyl((cx,cy,h*.45),(rad*1.7,rad*1.7,h*.9),GOLD,n=24,top=.08,metal=1,rough=.38)

def pyramid(x,y,s):
    for i in range(14):
        w=s*(1-i/14.5);k=random.uniform(.85,1.1)
        box((x,y,(i+.5)*s*.045),(w,w,s*.047),(round(.55*k,3),round(.33*k,3),round(.13*k,3)),bevel=s*.004)
    cyl((x,y,14*s*.045+s*.03),(s*.11,s*.11,s*.065),GOLD,n=4,top=0,metal=1,rough=.25,emit=.6)

def desert(dawn=False):
    world((.45,.17,.09) if dawn else (.008,.014,.05),.8)
    box((0,0,-.5),(600,600,1),SAND)
    pyramid(0,30,24);pyramid(-24,48,18);pyramid(27,60,20)
    for i in range(20):
        ball((random.uniform(-70,70),random.uniform(8,100),-1),(random.uniform(8,22),random.uniform(5,14),random.uniform(2.2,3.6)),SAND)
    if dawn:
        sun=ball((-9,110,9),(14,14,14),(1,.45,.08),emit=6)
        anim(lambda t:setattr(sun.location,"z",5+t*1.3))
        light("SUN",(0,0,20),2.0,(1,.55,.28),rot=(math.radians(68),0,math.radians(-35)))
    else:
        ball((16,110,34),(7,7,7),(.8,.85,1),emit=5)
        for i in range(260): ball((random.uniform(-110,110),120,random.uniform(8,70)),(.3,.3,.3),(1,1,1),emit=6)
        light("SUN",(0,0,20),1.4,(.45,.6,1),rot=(math.radians(55),0,math.radians(35)))

def camera(p0,p1,a0,a1,lens=32,shake=0.0):
    c=bpy.data.cameras.new("c");c.lens=lens
    o=bpy.data.objects.new("c",c);S.collection.objects.link(o);S.camera=o
    p0,p1,a0,a1=map(Vector,(p0,p1,a0,a1))
    def f(t):
        u=min(1,t/A.seconds);u=u*u*(3-2*u)*.7+u*.3
        p=p0.lerp(p1,u);a=a0.lerp(a1,u)
        p+=Vector((math.sin(t*37),0,math.cos(t*43)))*shake
        o.location=p;o.rotation_euler=(a-p).to_track_quat("-Z","Y").to_euler()
    anim(f)

def ease(t,a,b):
    u=max(0,min(1,(t-a)/(b-a)));return u*u*(3-2*u)
D=A.seconds; i=A.scene
if i==0:
    desert();g=Person((2.2,3,0),face=-.25,scale=1.2)
    for x in(-4,4): torch(x,9,2,500)
    camera((0,-14,7),(1,-4,2.8),(0,28,6),(0,25,5),30)
elif i==1:
    hall();g=Person((0,4,0));anubis(17)
    def f(t):
        u=ease(t,D*.3,D*.75)
        g.root.rotation_euler.x=-math.pi/2*(1-u);g.root.location.z=.25*(1-u)
    anim(f);torch(-2,5,1.6,120)
    camera((3.2,-1,1.2),(.4,-.5,2.2),(0,4,.6),(0,4,1.7),38)
elif i==2:
    hall();anubis(11,1.15);g=Person((-1.2,5,0),face=math.pi)
    camera((0,-2,1),(0,3.2,3),(0,11,3),(0,11,5.6),30)
elif i==3:
    hall();anubis(20)
    coins(-1.8,9,650,3,2.1);coins(2.6,11,550,2.6,1.9);coins(.3,14,400,2.4,2.4)
    for x,y in((-3.5,6),(3.4,7),(1.2,7.5)):
        box((x,y,.4),(1.2,.8,.8),STONE,bevel=.05);box((x,y,.85),(1.24,.84,.14),GOLD,metal=1,rough=.3)
        ball((x,y,1.02),(.35,.35,.3),random.choice((TEAL,RED,BLUE)),emit=2)
    light("AREA",(0,6,4),220,(1,.75,.35),3);g=Person((.2,3.5,0),face=math.pi)
    camera((-4,-1,3.8),(2.5,.5,2.4),(0,10,1.2),(0,10,1.4),34)
elif i==4:
    hall();g=Person((-.4,1,0),face=math.pi)
    T=[Person((x,y,0),"thief") for x,y in((-1.7,15),(0,16),(1.8,14.6))]
    for p in T:
        cyl((0,0,-.85),(.1,.1,.5),STONE,parent=p.arms[0])
        fs,l=flame((0,0,-.55),.8,0)
        for o in fs:o.parent=p.arms[0]
        p.lamp=light("POINT",(0,0,0),80,(1,.45,.12))
    def f(t):
        for k,p in enumerate(T):
            p.root.location.y=(15,16,14.6)[k]-t*1.15;p.walk(t+k*.3);p.arms[0].rotation_euler.x=-1.9
            p.lamp.location=(p.root.location.x-.5,p.root.location.y-.8,2.3)
    anim(f);camera((1.6,-3.5,2.7),(1.1,-2,2.4),(0,9,1.3),(0,7,1.4),45)
elif i==5:
    hall();g=Person((0,3,0))
    T=[Person((x,7,0),"thief") for x in(-2,0,2)]
    cof=[]
    for x in(-3.3,3.3):
        for y in(5,9,13):
            box((x,y,.55),(1.3,2.6,1.1),SAND,bevel=.1)
            cof.append((box((x,y,1.22),(1.4,2.7,.25),GOLD,metal=1,rough=.35,bevel=.1),x))
    def f(t):
        for k,p in enumerate(T):
            p.walk(t+k,.6,.3);p.root.location.y=7-min(t,D*.6)*.35;p.arms[0].rotation_euler.x=-1.2
        g.arms[1].rotation_euler.x=-1.2*ease(t,0,1.2)
        for n,(o,x) in enumerate(cof):
            u=ease(t,D*.55+n*.12,D*.85+n*.12);o.location.x=x+(1 if x>0 else -1)*.7*u;o.rotation_euler.y=(1 if x>0 else -1)*.45*u
    anim(f);camera((0,-4,3.6),(0,-2,2.6),(0,7,1),(0,8,1.2),32)
elif i==6:
    hall();M=[]
    for row,y in enumerate((8,11,14)):
        for x in(-2.7,-.9,.9,2.7): M.append((Person((x+(row%2)*.3,y,-2.6),"mummy"),y,random.random()))
    def f(t):
        for p,y,ph in M:
            u=ease(t,ph*1.4,ph*1.4+1.8);p.root.location.z=-2.6*(1-u)
            walking=max(0,t-D*.45)
            p.root.location.y=y-walking*.9;p.walk(t+ph*5,.55,.4*ease(t,D*.45,D*.55))
            for a in p.arms:a.rotation_euler.x=-1.45*u+.06*math.sin(t*3+ph*7)
    anim(f);light("POINT",(0,6,.3),120,(.1,.9,.8),1)
    camera((2.5,0,.9),(-1,-.5,2.2),(0,10,1.5),(0,9,1.4),30)
elif i==7:
    hall();T=[Person((x,y,0),"thief") for x,y in((-1.6,9),(.3,10.5),(1.7,8.5))]
    door=box((0,16,9),(10,.6,7),SAND,bevel=.1)
    for k in range(5): box((0,-.35,-2.6+k*1.3),(9,.12,.18),GOLD,parent=door,metal=1,rough=.4)
    eyes=[ball((x,15.4,4.6),(.9,.3,.4),(1,.6,.05)) for x in(-1.3,1.3)]
    E=mat((1,.6,.05),0.001)
    for e in eyes:e.data.materials[0]=E
    def f(t):
        door.location.z=9-5.5*ease(t,D*.3,D*.5)
        for k,p in enumerate(T):
            p.root.location.y=(9,10.5,8.5)[k]-t*2.3;p.walk(t+k,1.8,.9)
        u=ease(t,D*.62,D*.82)
        for e in eyes:e.scale=(u,u,u)
        E.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=20*u
    anim(f);camera((0,-9,2.2),(0,-6,2.6),(0,10,2),(0,16,3.6),32,shake=.035)
elif i==8:
    hall()
    for k in range(4): box((0,13+k*.8,.25+k*.3),(7-k,3,.5+k*.02),SAND,bevel=.05)
    box((0,16,3.4),(2.6,.5,4),GOLD,metal=1,rough=.35,bevel=.15)
    box((0,15.3,1.9),(2,1.4,.5),GOLD,metal=1,rough=.3,bevel=.08)
    p=Person((0,14.9,1.35),"pharaoh",scale=1.45)
    for h in p.hips:h.rotation_euler.x=-1.4
    for x in(-2.2,2.2): torch(x,13,2.6,250)
    g=Person((0,7.5,0),face=math.pi)
    anim(lambda t:setattr(p.arms[0].rotation_euler,"x",-1.5*ease(t,D*.45,D*.7)))
    anim(lambda t:setattr(g.root.rotation_euler,"x",-.35*math.sin(math.pi*ease(t,D*.1,D*.6))))
    light("AREA",(0,11,6),250,(1,.7,.3),2)
    camera((-3.5,1,3.2),(0,9,3.4),(0,15,2.6),(0,15,3.4),40)
else:
    desert(dawn=True)
    box((0,1,.15),(5,8,.3),STONE,bevel=.1)
    for x in(-2.3,2.3): box((x,-1,2),(.9,.9,4),STONE,bevel=.08)
    box((0,-1,4.2),(6,1.1,.6),STONE,bevel=.08)
    g=Person((0,2,.3),face=math.pi)
    def f(t):
        g.root.location.y=2+min(t,D*.4)*.5
        if t<D*.4:g.walk(t,.7,.35)
        else:g.walk(0,1,0)
        g.root.rotation_euler.z=math.pi+math.pi*ease(t,D*.65,D*.85)
    anim(f);camera((1.2,-6,2.2),(0,-8,4.5),(0,10,2.2),(0,20,3.5),32)

S.render.engine="CYCLES";c=S.cycles
c.device="CPU";c.samples=A.samples;c.use_denoising=True;c.max_bounces=3;c.use_adaptive_sampling=True;c.adaptive_threshold=.08;c.sample_clamp_indirect=4
S.render.use_persistent_data=True
S.render.resolution_x=A.width;S.render.resolution_y=A.height
S.view_settings.view_transform="AgX";S.view_settings.look="AgX - Medium High Contrast";S.view_settings.exposure=.35
S.render.image_settings.file_format="JPEG";S.render.image_settings.quality=92
frames=[int(A.still*(N-1))] if A.still>=0 else range(N)
for fr in frames:
    for fn in UPD:fn(fr/A.fps)
    S.render.filepath=f"{A.out}/s{A.scene:02d}_{fr:04d}.jpg"
    bpy.ops.render.render(write_still=True)
