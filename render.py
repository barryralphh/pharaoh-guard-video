import bpy, os, sys, math, random, argparse, json
from mathutils import Vector
ap=argparse.ArgumentParser()
for a,d in (("scene",0),("seconds",6.0),("fps",24),("width",960),("height",540),("samples",16),("part",0),("parts",1),("still",-1.0)):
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


HERE=os.path.dirname(os.path.abspath(__file__))
S.render.fps=A.fps
CACHE={}
def load(name):
    """import a glb once, return template objects and new actions"""
    if name not in CACHE:
        o0=set(bpy.data.objects);a0=set(bpy.data.actions)
        bpy.ops.import_scene.gltf(filepath=f"{HERE}/assets/{name}.glb")
        new=[o for o in bpy.data.objects if o not in o0]
        acts={a.name.split("_Rig")[0]:a for a in bpy.data.actions if a not in a0}
        for o in new:
            if o.animation_data:o.animation_data_clear()
            for c in list(o.users_collection):c.objects.unlink(o)
        CACHE[name]=(new,acts)
    return CACHE[name]
def place(name,loc,rz=0.0,scale=1.0,mt=None,hide=()):
    new,acts=load(name); m={}
    for o in new:
        if o.name.startswith("Icosphere") or any(h in o.name for h in hide): continue
        c=o.copy();S.collection.objects.link(c);m[o]=c
        if mt and c.type=="MESH":
            c.data=c.data.copy();c.data.materials.clear();c.data.materials.append(mt)
    r=empty(loc);r.rotation_euler.z=rz;r.scale=(scale,)*3
    for o,c in m.items():
        if o.parent in m:c.parent=m[o.parent];c.matrix_parent_inverse=o.matrix_parent_inverse.copy()
        else:c.parent=r
        for md in c.modifiers:
            if md.type=="ARMATURE" and md.object in m:md.object=m[md.object]
    return r,m,acts
def pose(arm,act,frame):
    for fc in act.fcurves:
        try: prop=arm.path_resolve(fc.data_path,False)
        except ValueError: continue
        d=prop.data; k=prop.path_from_id().rsplit(".",1)[-1]
        getattr(d,k)[fc.array_index]=fc.evaluate(frame)
WEAPONS=("1H_","2H_","Badge","Rectangle","Round","Spike","Knife","Throwable","Spellbook","Mug","_Wand")
class Char:
    def __init__(s,name,loc,rz=0.0,scale=1.0,clips=("Idle",),keep=()):
        hide=[w for w in WEAPONS if w not in keep]
        if keep: hide=[h for h in hide if not any(k.startswith(h) for k in keep)]+[n for n in ("1H_Sword_Offhand",) if n not in keep]
        s.root,m,s.acts=place(name,loc,rz,scale,hide=hide)
        s.arm=[c for c in m.values() if c.type=="ARMATURE"][0]
        s.ph=random.random()*2
        s.clips=clips  # list of (start_seconds, action, loop)
        if isinstance(clips[0],str): s.clips=((0,clips[0],True),)
        s.root.scale=(scale*.92,scale*.92,scale*1.18)
        anim(s.update)
    def update(s,t):
        st,name,loop=[c for c in s.clips if c[0]<=t or c is s.clips[0]][-1]
        a=s.acts[name];f0,f1=a.frame_range
        f=(max(0,t-st)+(s.ph if loop else 0))*A.fps
        pose(s.arm,a,f0+(f%max(1,f1-f0) if loop else min(f,f1-f0)))
        s.arm.pose.bones["head"].scale=(.66,.66,.66)

def stonemat(name,c1,c2,scale=3.0,bump=.5):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;L=nt.links
    b=nt.nodes["Principled BSDF"];b.inputs["Roughness"].default_value=.85
    tc=nt.nodes.new("ShaderNodeNewGeometry")
    n=nt.nodes.new("ShaderNodeTexNoise");n.inputs["Scale"].default_value=scale;n.inputs["Detail"].default_value=8;n.inputs["Roughness"].default_value=.68
    L.new(tc.outputs["Position"],n.inputs["Vector"])
    r=nt.nodes.new("ShaderNodeValToRGB");e=r.color_ramp.elements
    e[0].position=.35;e[0].color=(*c1,1);e[1].position=.68;e[1].color=(*c2,1)
    L.new(n.outputs["Fac"],r.inputs["Fac"]);L.new(r.outputs["Color"],b.inputs["Base Color"])
    bm=nt.nodes.new("ShaderNodeBump");bm.inputs["Strength"].default_value=bump;bm.inputs["Distance"].default_value=.15
    L.new(n.outputs["Fac"],bm.inputs["Height"]);L.new(bm.outputs["Normal"],b.inputs["Normal"])
    return m
WALL=stonemat("wall",(.16,.09,.04),(.42,.27,.12),2.2)
FLOOR=stonemat("floor",(.08,.055,.035),(.24,.17,.10),1.6,.7)
COL=stonemat("col",(.28,.17,.07),(.60,.42,.20),4,.35)
SANDM=stonemat("sand",(.42,.24,.09),(.62,.40,.17),.35,.6)
def skin(o,m):
    o.data.materials.clear();o.data.materials.append(m);return o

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
def torch(x,y,z=2.6,power=90,rz=0.0):
    place("torch_mounted",(x,y,z-.6),rz,1.3)
    flame((x+.45*math.sin(rz),y-.45*math.cos(rz),z+.25),.9,power)

GLYPH=[]
def glyphs(side,x,y0):
    """a column of carved symbols on a side wall"""
    for k in range(9):
        z=1.0+k*.48;kind=random.randrange(4)
        for n in range(random.randint(2,3)):
            yy=y0+(n-1)*.27
            if kind==0: box((x,yy,z),(.05,.07,.32),GOLD,metal=1,rough=.4)
            elif kind==1: cyl((x,yy,z),(.22,.22,.05),GOLD,n=12,rot=(0,math.pi/2,0),metal=1,rough=.4)
            elif kind==2: cyl((x,yy,z),(.24,.24,.05),(.03,.16,.3),n=3,rot=(0,math.pi/2,0))
            else: box((x,yy,z),(.05,.22,.07),(.3,.05,.02))

def column(x,y):
    skin(cyl((x,y,.2),(1.7,1.7,.4),SAND,n=24,bevel=.05),COL)
    skin(cyl((x,y,2.9),(1.15,1.15,5.0),SAND,n=24,top=.86),COL)
    for k in range(12):
        a=k*math.pi/6
        skin(cyl((x+.5*math.cos(a),y+.5*math.sin(a),2.9),(.2,.2,4.9),SAND,n=8,top=.85),COL)
    for z,c in((.75,(.02,.12,.32)),(1.0,GOLD),(4.55,GOLD),(4.8,(.3,.04,.02)),(5.05,(.02,.12,.32))):
        cyl((x,y,z),(1.4,1.4,.17),c,n=32,metal=1 if c==GOLD else 0,rough=.4)
    skin(cyl((x,y,5.75),(1.25,1.25,.9),SAND,n=16,top=1.75,bevel=.04),COL)
    skin(box((x,y,6.4),(2.3,2.3,.45),SAND,bevel=.08),COL)

def hall(width=12,depth=26,beams=True):
    world((.012,.012,.028),1)
    for ix in range(-8,9,4):
        for iy in range(-8,depth+2,4): place("floor_tile_large",(ix,iy,0),random.choice((0,1,2,3))*math.pi/2,1.0,mt=FLOOR)
    for side in(-1,1):
        for y in range(-8,depth,4): place("wall",(side*(width/2+.6),y+2,0),side*-math.pi/2,1.0,mt=WALL)
        skin(box((side*(width/2+1.2),depth/2-4,6),(1,depth+8,5),SAND),WALL)
        for y in range(3,depth,5):
            column(side*(width/2-1.3),y)
            glyphs(side,side*(width/2+.05),y+2.5)
            torch(side*(width/2+.05),y+2.5-.9,3.0,110,-side*math.pi/2)
        for z in(5.3,.55): box((side*(width/2),depth/2-4,z),(.12,depth+8,.16),GOLD,metal=1,rough=.45)
    for x in range(-6,7,4): place("wall",(x,depth,0),0,1.0,mt=WALL)
    skin(box((0,depth+.4,6.5),(width+4,1,6),SAND),WALL)
    for y in range(3,depth,5) if beams else (): skin(box((0,y,6.95),(width+2,1.0,.7),SAND,bevel=.1),COL)
    light("AREA",(0,3,6.3),140,(.3,.45,1),5)
    light("AREA",(0,depth-4,6),160,(1,.6,.25),3)
    for i in range(90):  # floating dust
        ball((random.uniform(-4,4),random.uniform(0,16),random.uniform(.5,5)),(.018,.018,.018),(1,.75,.4),emit=3)
def anubis(y=12,s=1.0,eyes=True):
    obs=mat((.012,.012,.016),metal=.6,rough=.28)
    skin(box((0,y,.45),(3.4*s,2.4*s,.9),SAND,bevel=.1),COL)
    box((0,y,.95),(3.0*s,2.0*s,.12),GOLD,metal=1,rough=.35)
    r,m,acts=place("Skeleton_Warrior",(0,y,1.0),0,2.3*s,mt=obs,hide=("Head","Helmet","Eyes","Jaw"))
    pose([c for c in m.values() if c.type=="ARMATURE"][0],acts["Idle"],0)
    hz=1.0+2.3*s*1.75
    def part(o):
        o.data.materials.clear();o.data.materials.append(obs);return o
    part(ball((0,y,hz),(1.5*s,1.35*s,1.4*s),DARK))
    part(cyl((0,y-.95*s,hz-.2*s),(.75*s,.62*s,1.3*s),DARK,n=20,top=.45,rot=(math.pi/2,0,0),bevel=.08))
    for x in(-.42,.42):
        part(cyl((x*s,y,hz+1.15*s),(.5*s,.28*s,1.5*s),DARK,n=16,top=0,rot=(0,x*.3,0)))
        box((x*1.75*s,y+.05,hz-.55*s),(.38*s,.55*s,1.5*s),GOLD,metal=1,rough=.3,bevel=.12)
        for k in range(4): box((x*1.75*s,y-.25*s,hz-1.1*s+k*.32*s),(.4*s,.06,.1*s),(.02,.1,.35))
        ball((x*.75*s,y-.66*s,hz+.12*s),(.24*s,.1*s,.13*s),TEAL,emit=30 if eyes else 0)
    cyl((0,y,hz-.78*s),(2.0*s,1.3*s,.22*s),GOLD,n=32,metal=1,rough=.3)
    cyl((1.7*s,y-.3,1+2.4*s),(.13,.13,4.8*s),GOLD,metal=1,rough=.3)
    l=light("POINT",(0,y-1.8*s,hz),90,(.1,.9,.85),.4)
    anim(lambda t:setattr(l.data,"energy",60+90*max(0,math.sin(t*1.6))))

def coins(cx,cy,n,rad,h):
    proto=cyl((cx,cy,.05),(.22,.22,.04),GOLD,n=12,metal=1,rough=.22)
    for i in range(n):
        r=rad*math.sqrt(random.random());a=random.random()*6.283
        o=proto.copy();S.collection.objects.link(o)
        o.location=(cx+r*math.cos(a),cy+r*math.sin(a),max(.03,h*(1-r/rad)*random.uniform(.8,1.05)))
        o.rotation_euler=(random.uniform(-.6,.6),random.uniform(-.6,.6),0)
    cyl((cx,cy,h*.45),(rad*1.7,rad*1.7,h*.9),GOLD,n=24,top=.08,metal=1,rough=.38)

BRICK=None
def pyramid(x,y,s):
    global BRICK
    if BRICK is None:
        BRICK=stonemat("brick",(.34,.19,.07),(.62,.40,.17),.9,.6)
        nt=BRICK.node_tree;b=nt.nodes["Principled BSDF"];L=nt.links
        g=nt.nodes.new("ShaderNodeNewGeometry");sep=nt.nodes.new("ShaderNodeSeparateXYZ");L.new(g.outputs["Position"],sep.inputs[0])
        def M(op,a,v):
            n=nt.nodes.new("ShaderNodeMath");n.operation=op;L.new(a,n.inputs[0]);n.inputs[1].default_value=v;return n.outputs[0]
        line=M("GREATER_THAN",M("FRACT",M("MULTIPLY",sep.outputs["Z"],1.6),0),.14)
        mul=nt.nodes.new("ShaderNodeMix");mul.data_type="RGBA";mul.blend_type="MULTIPLY";mul.inputs[0].default_value=1
        src=b.inputs["Base Color"].links[0].from_socket
        L.new(src,mul.inputs[6])
        shade=nt.nodes.new("ShaderNodeMapRange");L.new(line,shade.inputs[0]);shade.inputs[3].default_value=.35
        L.new(shade.outputs[0],mul.inputs[7]);L.new(mul.outputs[2],b.inputs["Base Color"])
    n=30;h=s*.64
    for k in range(n):
        w=s*(1-k/(n+1.5))*random.uniform(.985,1.012)
        skin(cyl((x,y,(k+.5)*h/n),(w*1.414,w*1.414,h/n*1.03),SAND,n=4,top=1-.7/(n+1.5-k),rot=(0,0,.62),bevel=s*.003),BRICK)
    cyl((x,y,h+s*.025),(s*.1,s*.1,s*.07),GOLD,n=4,top=0,rot=(0,0,.62),metal=1,rough=.2,emit=1.2)

def desert(dawn=False):
    world((.45,.17,.09) if dawn else (.008,.014,.05),.8)
    skin(box((0,0,-.5),(600,600,1),SAND),SANDM)
    if dawn:
        nt=S.world.node_tree;L=nt.links;bg=nt.nodes["Background"]
        tc=nt.nodes.new("ShaderNodeTexCoord");sp=nt.nodes.new("ShaderNodeSeparateXYZ");L.new(tc.outputs["Generated"],sp.inputs[0])
        rp=nt.nodes.new("ShaderNodeValToRGB");e=rp.color_ramp.elements
        e[0].position=0;e[0].color=(1,.32,.04,1);e[1].position=.14;e[1].color=(.5,.08,.1,1)
        n=rp.color_ramp.elements.new(.45);n.color=(.015,.02,.11,1)
        L.new(sp.outputs["Z"],rp.inputs[0]);L.new(rp.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.9
    pyramid(0,30,24);pyramid(-24,48,18);pyramid(27,60,20)
    for i in range(35):
        ball((random.uniform(-70,70),random.uniform(8,100),-1),(random.uniform(8,22),random.uniform(5,14),random.uniform(2.2,3.6)),SAND).data.materials.__setitem__(0,SANDM) if i<20 else None
    if dawn:
        sun=ball((-9,110,9),(14,14,14),(1,.45,.08),emit=6)
        anim(lambda t:setattr(sun.location,"z",5+t*1.3))
        light("SUN",(0,0,20),3.6,(1,.55,.28),rot=(math.radians(76),0,math.radians(-72)))
    else:
        ball((16,110,34),(7,7,7),(.8,.85,1),emit=5)
        for i in range(260): ball((random.uniform(-110,110),120,random.uniform(8,70)),(.3,.3,.3),(1,1,1),emit=6)
        light("SUN",(0,0,20),2.6,(.45,.6,1),rot=(math.radians(62),0,math.radians(68)));light("SUN",(0,0,20),.7,(1,.45,.2),rot=(math.radians(75),0,math.radians(-75)))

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
def lift(o,fn): anim(lambda t:fn(o,t))
D=A.seconds;i=A.scene
THIEF=("Rogue_Hooded","Barbarian","Rogue")
def hero(loc,rz=0.0,clips=("Idle",),scale=1.15): return Char("Knight",loc,rz,scale,clips,keep=("1H_Sword","Badge"))
if i==0:
    desert();hero((1.9,-2.5,0),-.35,scale=1.5)
    for x in(-4,4): skin(box((x,4,1.2),(.8,.8,2.4),SAND,bevel=.1),COL);flame((x,4,2.5),1.6,500)
    light("AREA",(-1,-6,4),250,(1,.55,.25),3)
    camera((-.5,-13,4.2),(.6,-9.5,2.4),(0,12,4.5),(0,12,4.2),35)
elif i==1:
    hall();anubis(17);hero((0,4,0),.5,((0,"Lie_Idle",True),(D*.35,"Lie_StandUp",False),(D*.35+2.2,"Idle",True)),1.3)
    torch(-2,6,1.8,150);light("AREA",(2,1,4),120,(1,.65,.35),2)
    camera((5,-3.5,3.2),(3,-2.2,2.8),(0,4.5,1),(0,4.5,1.6),40)
elif i==2:
    hall(beams=False);anubis(11,1.75);hero((-2,4,0),math.pi)
    light("AREA",(0,7,2),140,(.2,.8,.8),2)
    camera((.8,-3.5,1.2),(.2,0,1.4),(0,11,4),(0,11,7),26)
elif i==3:
    hall();anubis(20)
    coins(-2,10,800,3,2.0);coins(2.3,11.5,700,2.8,2.2);coins(0,14.5,500,2.6,2.6)
    for x,y,r in((-2.6,7,.5),(2.7,7.6,-.5),(.6,8.6,.1)):
        place("chest_gold",(x,y,0),r,1.3);light("POINT",(x,y-.6,1.6),60,(1,.7,.2),.3)
    for k in range(14): place(random.choice(("coin_stack_large","coin_stack_medium","coin_stack_small")),(random.uniform(-3.5,3.5),random.uniform(5,8),0),random.random()*6,1.3)
    hero((-1.3,3.6,0),2.6);light("AREA",(0,7,4.5),300,(1,.72,.3),3)
    camera((3,-1.5,3.4),(1.2,.5,2.7),(-.3,9,1.1),(-.3,9,1.2),36)
elif i==4:
    hall();hero((-1.6,2,0),math.pi-.5,("2H_Melee_Idle",))
    for k,(x,y) in enumerate(((-1.2,13),(.5,11.8),(2,13.4))):
        c=Char(THIEF[k],(x,y,0),0,1.2,("Walking_A",),keep=("Knife",))
        lift(c.root,lambda o,t,y=y:setattr(o.location,"y",y-t*.9))
        f,l=flame((x+.6,y,1.9),.8,110)
        cyl((x+.6,y,1.65),(.1,.1,.7),STONE)
    light("AREA",(0,4,3.5),110,(.35,.5,1),2)
    camera((.3,-2.6,2.5),(.2,-1,2.2),(0,9,1.3),(0,9,1.3),45)
elif i==5:
    hall();hero((0,5,0),0,((0,"Idle",True),(1.0,"2H_Melee_Idle",True)),1.35)
    for k,x in enumerate((-2.4,.2,2.5)):
        Char(THIEF[k],(x,9+abs(x)*-.3,0),0,1.2,("Idle",),keep=("Knife",))
    for x in(-3,3):
        for y in(6,11): skin(box((x,y,.45),(1.2,2.4,.9),SAND,bevel=.12),COL);box((x,y,1.0),(1.3,2.5,.2),GOLD,metal=1,rough=.35,bevel=.1)
    light("AREA",(2,1,4),200,(1,.6,.3),2);light("AREA",(-3,8,4),150,(.2,.6,1),2)
    camera((2.2,-.5,1.4),(.8,.4,1.6),(0,7,1.6),(0,7,1.6),40)
elif i==6:
    hall();names=("Skeleton_Warrior","Skeleton_Minion","Skeleton_Rogue","Skeleton_Mage")
    for row,y in enumerate((6.5,9,11.5)):
        for k,x in enumerate((-2.6,-.9,.9,2.6)):
            st=random.random()*1.2
            c=Char(names[(k+row)%4],(x+(row%2)*.4,y,0),0,1.2,((0,"Skeletons_Inactive_Floor_Pose",False),(st,"Skeletons_Awaken_Floor",False),(st+2.3,"Walking_D_Skeletons",True)))
            lift(c.root,lambda o,t,y=y,st=st:setattr(o.location,"y",y-max(0,t-st-2.3)*.8))
    light("POINT",(0,8,.4),250,(.1,.9,.7),1);light("AREA",(0,2,4),150,(.2,.7,1),3)
    camera((2.6,.2,1.3),(-1,0,2.2),(0,9,1.1),(0,9,1.1),32)
elif i==7:
    hall(beams=False)
    for k,x in enumerate((-1.7,.2,1.8)):
        y=(8,9.5,7.5)[k]
        c=Char(THIEF[k],(x,y,0),0,1.2,("Running_A",),keep=("Knife",))
        lift(c.root,lambda o,t,y=y:setattr(o.location,"y",y-t*1.6))
    g=Char("Skeleton_Warrior",(0,17,0),0,3.6,("Taunt",))
    for x in(-.55,.55): ball((x,14.2,5.5),(.45,.25,.28),(1,.3,.02),emit=30)
    light("POINT",(0,13,.8),1500,(1,.22,.03),1);light("AREA",(-4,13,7),500,(1,.1,.02),3);light("AREA",(0,3,5),150,(.3,.45,1),3)
    light("AREA",(3,-1,4),220,(.55,.65,1),3);camera((2.4,-5,4),(1.4,-3,3.6),(0,12,3.6),(0,15,5),28,shake=.03)
elif i==8:
    hall()
    for k in range(4): skin(box((0,12.6+k*.8,.2+k*.28),(7-k,3,.4+k*.04),SAND,bevel=.05),COL)
    box((0,16.4,3.6),(3,.4,5),GOLD,metal=1,rough=.38,bevel=.3)
    cyl((0,16.15,5.4),(3.6,3.6,.12),GOLD,n=40,rot=(math.pi/2,0,0),metal=1,rough=.35,emit=.25)
    Char("Mage",(0,14.6,1.45),0,1.9,("Spellcast_Raise",),keep=())
    for o in list(S.collection.objects):
        if "Hat" in o.name:o.hide_render=True
    hz=1.45+1.9*2.12
    cyl((0,14.62,hz),(1.25,1.15,.3),GOLD,n=32,metal=1,rough=.25)
    cyl((0,14.68,hz+.65),(1.1,1.0,1.1),WHITE,n=32,top=.45)
    ball((0,14.68,hz+1.3),(.55,.5,.5),WHITE)
    for x in(-.82,.82):
        box((x,14.5,hz-.75),(.36,.35,1.5),GOLD,metal=1,rough=.3,bevel=.14)
        for k in range(5): box((x,14.3,hz-1.3+k*.27),(.38,.05,.09),(.02,.1,.35))
    ball((0,14.0,hz+.1),(.16,.16,.34),(.02,.8,.75),emit=8)
    hero((0,7.8,0),math.pi,("Idle",))
    for x in(-2.6,2.6): skin(cyl((x,13,1),(.7,.7,2),SAND,n=12,bevel=.05),COL);flame((x,13,2.1),1.8,300)
    light("AREA",(0,11,6),300,(1,.75,.35),2)
    camera((-3,.5,3),(-.8,4,3.6),(0,14.5,3.9),(0,14.5,4.6),38)
else:
    desert(dawn=True)
    skin(box((0,1,.15),(5,8,.3),SAND,bevel=.1),FLOOR)
    for x in(-2.5,2.5): column(x,0)
    skin(box((0,0,7),(7.6,1.6,.8),SAND,bevel=.1),COL)
    hero((0,2,.3),math.pi,((0,"Walking_A",True),(D*.4,"Idle",True)),1.5)
    light("AREA",(2,-4,3),120,(1,.7,.45),3)
    camera((2,-10,2.6),(.8,-8,3),(0,6,2.8),(0,8,3.2),32)
S.render.engine="CYCLES";c=S.cycles
c.device="CPU";c.samples=A.samples;c.use_denoising=True;c.max_bounces=3;c.use_adaptive_sampling=True;c.adaptive_threshold=.08;c.sample_clamp_indirect=4
S.render.use_persistent_data=True
S.render.resolution_x=A.width;S.render.resolution_y=A.height
S.view_settings.view_transform="AgX";S.view_settings.look="AgX - Medium High Contrast";S.view_settings.exposure=.35
S.render.image_settings.file_format="JPEG";S.render.image_settings.quality=92
S.use_nodes=True
nt=S.node_tree;rl=[n for n in nt.nodes if n.type=="R_LAYERS"][0];comp=[n for n in nt.nodes if n.type=="COMPOSITE"][0]
gl=nt.nodes.new("CompositorNodeGlare");gl.glare_type="FOG_GLOW";gl.quality="HIGH";gl.threshold=1.2;gl.mix=-.35;gl.size=7
nt.links.new(rl.outputs["Image"],gl.inputs["Image"]);nt.links.new(gl.outputs["Image"],comp.inputs["Image"])
S.camera.data.dof.use_dof=A.scene not in (0,9);S.camera.data.dof.focus_distance=(8,6,11,11,9,7,9,12,11,12)[A.scene];S.camera.data.dof.aperture_fstop=1.6
frames=[int(A.still*(N-1))] if A.still>=0 else range(A.part,N,A.parts)
for fr in frames:
    for fn in UPD:fn(fr/A.fps)
    S.render.filepath=f"{A.out}/s{A.scene:02d}_{fr:04d}.jpg"
    bpy.ops.render.render(write_still=True)

sys.stdout.flush()
os._exit(0)
