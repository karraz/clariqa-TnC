import bpy,math,random,sys,os
from math import sin,cos,pi,radians as rad
from mathutils import Vector
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,os.path.dirname(__file__))
from timing import *
W=os.path.dirname(os.path.abspath(__file__)); TX=W+'/tex'; os.makedirs(TX,exist_ok=True)
FONT=W+'/../audio/Fredoka700.ttf'
S=bpy.context.scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global S,_m,_me; S=bpy.context.scene; _m={}; _me={}
_m={};_me={}
def lin(c):
    c=c.lstrip('#');v=[int(c[i:i+2],16)/255 for i in(0,2,4)]
    return tuple(x/12.92 if x<.04045 else((x+.055)/1.055)**2.4 for x in v)+(1,)
def mat(c,rough=.22,emit=0,alpha=1,trans=0):
    k=(c,rough,emit,alpha,trans)
    if k in _m:return _m[k]
    m=bpy.data.materials.new(str(k)); m.use_nodes=True
    b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=lin(c); b.inputs['Roughness'].default_value=rough
    if emit: b.inputs['Emission Color'].default_value=lin(c); b.inputs['Emission Strength'].default_value=emit
    if alpha<1: b.inputs['Alpha'].default_value=alpha
    if trans: b.inputs['Transmission Weight'].default_value=trans
    _m[k]=m; return m
def imat(path,emit=0,alpha=False,rough=.25):
    k=(path,emit)
    if k in _m:return _m[k]
    m=bpy.data.materials.new(os.path.basename(path)); m.use_nodes=True; nt=m.node_tree
    b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(path)
    nt.links.new(t.outputs['Color'],b.inputs['Base Color']); b.inputs['Roughness'].default_value=rough
    if emit: nt.links.new(t.outputs['Color'],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=emit
    if alpha: nt.links.new(t.outputs['Alpha'],b.inputs['Alpha'])
    _m[k]=m; return m
def link(me,m,loc=(0,0,0),rot=(0,0,0),par=None,scale=None):
    o=bpy.data.objects.new('o',me); S.collection.objects.link(o)
    o.location=loc;o.rotation_euler=rot
    if scale:o.scale=scale
    if m is not None:
        if not me.materials: me.materials.append(None)
        o.material_slots[0].link='OBJECT'; o.material_slots[0].material=m
    if par:o.parent=par
    return o
def empty(loc=(0,0,0),par=None):
    o=bpy.data.objects.new('e',None);S.collection.objects.link(o);o.location=loc
    if par:o.parent=par
    return o
def smooth(me,f=True):
    for p in me.polygons:p.use_smooth=f
def boxmesh(w,d,h,bev=.035,taper=1):
    k=('b',round(w,3),round(d,3),round(h,3),bev,taper)
    if k in _me:return _me[k]
    import bmesh
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts:
        v.co.x*=w*(taper if v.co.z>0 else 1);v.co.y*=d;v.co.z=(v.co.z+.5)*h
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bev,w*.3,d*.3,h*.3),segments=2,affect='EDGES',profile=.5)
    me=bpy.data.meshes.new('box');bm.to_mesh(me);bm.free();_me[k]=me;return me
def box(w,d,h,c,loc=(0,0,0),par=None,rot=(0,0,0),bev=.035,taper=1,**k):
    """origin = bottom centre"""
    return link(boxmesh(w,d,h,bev,taper),c if not isinstance(c,str) else mat(c,**k),loc,rot,par)
def lathe(prof,seg=32,uv=False,sharp=False):
    k=('l',tuple(prof),seg)
    if k in _me:return _me[k]
    vs=[];fs=[];uvs=[];n=len(prof);zmax=max(p[1] for p in prof) or 1
    for i in range(seg+1):
        a=-pi/2-pi+2*pi*i/seg   # face (-Y) at u=.5
        for r,z in prof: vs.append((r*cos(a),r*sin(a),z)); uvs.append((i/seg,z/zmax))
    for i in range(seg):
        for j in range(n-1): fs.append((i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1))
    me=bpy.data.meshes.new('lathe');me.from_pydata(vs,[],fs)
    ul=me.uv_layers.new()
    for l in me.loops: ul.data[l.index].uv=uvs[l.vertex_index]
    import bmesh
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5);bm.to_mesh(me);bm.free()
    smooth(me);me.set_sharp_from_angle(angle=rad(40));_me[k]=me;return me
def cyl(r,h,c,loc=(0,0,0),par=None,rot=(0,0,0),seg=24,b=.03,r2=None,**k):
    r2=r if r2 is None else r2;b=min(b,h*.3,r*.3)
    return link(lathe([(0,0),(r-b,0),(r,b),(r2,h-b),(max(r2-b,0),h),(0,h)],seg),c if not isinstance(c,str) else mat(c,**k),loc,rot,par)
def ball(r,c,loc=(0,0,0),par=None,scale=None,**k):
    n=10;return link(lathe([(r*sin(pi*i/n) if 0<i<n else 0,-r*cos(pi*i/n)) for i in range(n+1)],20),mat(c,**k),loc,par=par,scale=scale)
def tube(pts,r,c,par=None,loc=(0,0,0),rot=(0,0,0),cyc=False,res=6):
    cu=bpy.data.curves.new('t','CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=4;cu.use_fill_caps=True;cu.resolution_u=res
    sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1);sp.use_cyclic_u=cyc
    for p,q in zip(sp.bezier_points,pts): p.co=q;p.handle_left_type=p.handle_right_type='AUTO'
    o=bpy.data.objects.new('t',cu);S.collection.objects.link(o);cu.materials.append(mat(c) if isinstance(c,str) else c)
    o.location=loc;o.rotation_euler=rot
    if par:o.parent=par
    return o
def studgrid(nx,ny,c,loc=(0,0,0),par=None,r=.3,h=.2,seg=12,**k):
    key=('s',nx,ny,r,h)
    if key not in _me:
        vs=[];fs=[]
        for ix in range(nx):
            for iy in range(ny):
                x=ix-(nx-1)/2;y=iy-(ny-1)/2;b=len(vs)
                for z,rr in((0,r),(h-.03,r),(h,r-.03)):
                    for i in range(seg):
                        a=2*pi*i/seg;vs.append((x+rr*cos(a),y+rr*sin(a),z))
                for l in(0,1):
                    for i in range(seg):
                        j=(i+1)%seg;fs.append((b+l*seg+i,b+l*seg+j,b+(l+1)*seg+j,b+(l+1)*seg+i))
                fs.append(tuple(b+2*seg+i for i in range(seg)))
        me=bpy.data.meshes.new('studs');me.from_pydata(vs,[],fs);smooth(me);me.set_sharp_from_angle(angle=rad(50));_me[key]=me
    return link(_me[key],c if not isinstance(c,str) else mat(c,**k),loc,par=par)
def brick(nx,ny,h,c,loc=(0,0,0),par=None,studs=True,**k):
    o=box(nx-.03,ny-.03,h-.015,c,loc,par,**k)
    if studs: studgrid(nx,ny,c,(0,0,h-.02),o,**k)
    return o

# ---------- printed faces ----------
Y='#f6c22d'
def face(who,ex):
    p=f'{TX}/{who}_{ex}.png'
    if os.path.exists(p):return p
    im=Image.new('RGB',(4096,1040),Y);d=ImageDraw.Draw(im);cx=2048;u=1020
    X=lambda x:cx+x*u
    Z=lambda z:1040-z*1020
    dk='#1d1512'
    def el(x,z,rx,rz,c):d.ellipse([X(x-rx),Z(z+rz),X(x+rx),Z(z-rz)],fill=c)
    def arc(x,z,rx,rz,a,b,w,c=dk):
        pts=[(X(x+rx*cos(rad(q))),Z(z+rz*sin(rad(q)))) for q in range(a,b+1,4)]
        for q in pts:d.ellipse([q[0]-w/2,q[1]-w/2,q[0]+w/2,q[1]+w/2],fill=c)
        d.line(pts,fill=c,width=w,joint='curve')
    old=who=='pakcik';mak=who=='mak'
    ez=.60;ex_=.19
    # brows
    bc='#8b8580' if old else dk
    lift={'sad':.0,'wow':.09,'smile':.04,'grin':.06,'talk':.05}.get(ex.split('-')[0],.02)
    for s in(-1,1):
        tilt=.05 if ex.startswith('sad') else -.01
        pts=[(X(s*.10),Z(ez+.15+lift+tilt)),(X(s*.20),Z(ez+.175+lift)),(X(s*.29),Z(ez+.145+lift-tilt))]
        d.line(pts,fill=bc,width=42 if old else(22 if mak else 34),joint='curve')
        for q in pts:
            w=(42 if old else(22 if mak else 34))/2;d.ellipse([q[0]-w,q[1]-w,q[0]+w,q[1]+w],fill=bc)
    blink=ex.endswith('-b')
    for s in(-1,1):
        if blink: arc(s*ex_,ez+.02,.065,.04,190,350,24)
        elif ex.startswith('grin'): arc(s*ex_,ez-.03,.07,.075,15,165,28)
        else:
            r=.068 if not ex.startswith('wow') else .078
            el(s*ex_,ez,r,r*1.12,dk);el(s*ex_+.022,ez+.03,.021,.021,'#ffffff')
            if mak: d.line([(X(s*(ex_+.05)),Z(ez+.05)),(X(s*(ex_+.10)),Z(ez+.085))],fill=dk,width=18)
        if old:
            arc(s*ex_,ez-.085,.08,.035,200,340,12,'#c9921a')
            for q in(-1,1): d.line([(X(s*.31),Z(ez+.02*q)),(X(s*.37),Z(ez+.05*q))],fill='#c9921a',width=12)
    if mak:
        for s in(-1,1): el(s*.30,.40,.07,.045,'#f0a24a')
    b=ex.split('-')[0];mz=.27;lc='#b5402f' if mak else dk
    if old: mz=.20
    if b=='neutral':arc(0,mz+.05,.11,.02,200,340,24,lc)
    if b=='sad':arc(0,mz-.05,.12,.07,25,155,26,lc)
    if b=='smile':arc(0,mz+.09,.17,.10,200,340,28,lc)
    if b in('grin','talk'):
        w,h=(.19,.16) if b=='grin' else(.11,.11)
        d.pieslice([X(-w),Z(mz+.08+h),X(w),Z(mz+.08-h)],0,180,fill='#5b1712')
        d.rectangle([X(-w*.86),Z(mz+.08),X(w*.86),Z(mz+.045)],fill='#ffffff')
        d.pieslice([X(-w*.5),Z(mz+.08-h*.35),X(w*.5),Z(mz+.08-h*.98)],0,360,fill='#d2483c')
    if b=='wow':el(0,mz+.02,.05,.06,'#5b1712')
    if old:
        for s in(-1,1): d.polygon([(X(0),Z(.40)),(X(s*.10),Z(.42)),(X(s*.26),Z(.31)),(X(s*.24),Z(.285)),(X(s*.1),Z(.325)),(X(0),Z(.33))],fill='#a7a29c')
    im=im.resize((2048,520),Image.LANCZOS);im.save(p);return p
def torso_print(kind,c):
    p=f'{TX}/torso_{kind}_{c[1:]}.png'
    if os.path.exists(p):return p
    im=Image.new('RGB',(1000,800),c);d=ImageDraw.Draw(im)
    dark=tuple(int(int(c[i:i+2],16)*.68) for i in(1,3,5));lite=tuple(min(255,int(int(c[i:i+2],16)*1.25+25)) for i in(1,3,5))
    if kind=='hoodie':
        d.polygon([(380,0),(620,0),(500,150)],fill='#f4f1ea');d.line([(360,0),(500,175),(640,0)],fill=dark,width=26)
        d.line([(500,175),(500,800)],fill=dark,width=16)
        for s in(-1,1):
            d.line([(500+s*70,110),(500+s*78,330)],fill='#f4f1ea',width=16);d.ellipse([500+s*78-14,320,500+s*78+14,350],fill='#f4f1ea')
            d.line([(500+s*110,760),(500+s*260,520)],fill=dark,width=16)
    if kind=='apron':
        d.polygon([(390,0),(610,0),(500,110)],fill=Y)
        d.rectangle([270,230,730,800],fill='#c8372d');d.line([(290,230),(350,0)],fill='#c8372d',width=40);d.line([(710,230),(650,0)],fill='#c8372d',width=40)
        d.rectangle([380,500,620,690],outline='#8e221b',width=14)
    if kind=='shirt':
        d.polygon([(400,0),(600,0),(500,120)],fill='#f4f1ea');d.line([(500,110),(500,800)],fill=dark,width=12)
        for y in range(200,800,140):d.ellipse([530,y,556,y+26],fill=lite)
    if kind=='suit':
        d.polygon([(330,0),(670,0),(500,420)],fill='#f4f1ea');d.polygon([(465,30),(535,30),(560,330),(500,400),(440,330)],fill='#b3261e')
        d.line([(330,0),(500,430),(500,800)],fill=dark,width=16);d.line([(670,0),(500,430)],fill=dark,width=16)
    if kind=='kurung':
        d.arc([380,-90,620,90],0,180,fill=lite,width=16);rnd=random.Random(3)
        for i in range(22):
            x,y=rnd.randint(80,920),rnd.randint(140,760)
            for q in range(5):d.ellipse([x+26*cos(q*1.256)-15,y+26*sin(q*1.256)-15,x+26*cos(q*1.256)+15,y+26*sin(q*1.256)+15],fill=lite)
            d.ellipse([x-10,y-10,x+10,y+10],fill='#f6d36a')
    im.save(p);return p
def sign(name,lines,bg,fg,size,w,h):
    p=f'{TX}/sign_{name}.png';im=Image.new('RGB',(w,h),bg);d=ImageDraw.Draw(im);f=ImageFont.truetype(FONT,size)
    for i,l in enumerate(lines):d.text((w/2,h*(i+.5)/len(lines)),l,font=f,fill=fg,anchor='mm')
    im.save(p);return p
def panel(w,h,m,loc,par=None,rot=(0,0,0)):
    """vertical picture facing -Y"""
    k=('p',w,h)
    if k not in _me:
        me=bpy.data.meshes.new('p');me.from_pydata([(-w/2,0,0),(w/2,0,0),(w/2,0,h),(-w/2,0,h)],[],[(0,1,2,3)])
        u=me.uv_layers.new()
        for i,q in enumerate([(0,0),(1,0),(1,1),(0,1)]):u.data[i].uv=q
        _me[k]=me
    return link(_me[k],m,loc,rot,par)

# ---------- minifigure ----------
class Fig:
    def __init__(s,who='x',shirt='#3a7bd5',legs='#2b3a55',kind='shirt',hair=None,hc='#1b1412',loc=(0,0,0),rz=0):
        s.who=who;s.r=empty(loc);s.r.rotation_euler.z=rad(rz);s.b=empty((0,0,0),s.r)
        box(1.9,.86,.32,legs,(0,0,1.58),s.b)
        s.legs=[]
        for q in(-1,1):
            p=empty((q*.49,0,1.6),s.b);s.legs.append(p)
            cyl(.42,.93,legs,(-.465,0,0),p,(0,pi/2,0))
            box(.93,.84,1.55,legs,(0,0,-1.6),p);box(.93,.34,.5,legs,(0,-.52,-1.6),p)
        s.t=empty((0,0,1.9),s.b)
        box(1.92,.92,1.6,shirt,(0,0,0),s.t,taper=.80,bev=.05)
        m=imat(torso_print(kind,shirt))
        me=bpy.data.meshes.new('tp');me.from_pydata([(-.9,-.465,.05),(.9,-.465,.05),(.73,-.465,1.55),(-.73,-.465,1.55)],[],[(0,1,2,3)])
        u=me.uv_layers.new()
        for i,q in enumerate([(.02,0),(.98,0),(.89,1),(.11,1)]):u.data[i].uv=q
        link(me,m,par=s.t)
        s.arms=[];s.hands=[]
        for q in(-1,1):
            a=empty((q*.80,0,1.28),s.t);s.arms.append(a)
            tube([(-q*.05,0,.02),(q*.22,-.02,-.22),(q*.30,-.10,-.66),(q*.28,-.42,-1.02)],.235,shirt,a)
            hc_=Vector((q*.28,-.66,-1.24));cyl(.13,.3,Y,(q*.28,-.38,-.99),a,(rad(180-48),0,0))
            h=empty(hc_,a);h.rotation_euler.x=rad(48)
            tube([(.22*cos(rad(g)),.22*sin(rad(g)),0) for g in range(-50,231,28)],.095,Y,h)
            for o in S.collection.objects[-1:]:o.scale.z=1.9
            s.hands.append(h)
        s.h=empty((0,0,1.6),s.t)
        cyl(.32,.12,Y,(0,0,-.04),s.h)
        s.head=link(lathe([(0,0),(.46,0),(.57,.04),(.63,.12),(.645,.2),(.645,.84),(.62,.93),(.55,1.0),(.45,1.03),(0,1.03)],48),mat(Y),(0,0,.06),par=s.h)
        s.ex=None;s.face('neutral')
        if hair:getattr(s,'h_'+hair)(hc)
    def shell(s,r,c,test,z=.52,sc=(1,1,1),dz=0,th=.12):
        import bmesh
        bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=48,v_segments=32,radius=r)
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if not test(v.co/r)],context='VERTS')
        for v in bm.verts:
            a=math.atan2(v.co.x,-v.co.y);v.co*=1+dz*sin(a*9+v.co.z*3)
        me=bpy.data.meshes.new('hair');bm.to_mesh(me);bm.free();smooth(me)
        o=link(me,mat(c),(0,0,z),par=s.h,scale=sc);md=o.modifiers.new('s','SOLIDIFY');md.thickness=th;md.offset=1;md.use_even_offset=False
        b=o.modifiers.new('b','BEVEL');b.width=.03;b.segments=2;return o
    def h_short(s,c):
        s.shell(.70,c,lambda v:v.z>.52 or(v.y>-.18 and v.z>-.42),z=.60,sc=(.955,1.0,.92),dz=.018)
        for i,(x,z,a) in enumerate([(-.40,.98,-34),(-.2,1.02,-28),(.02,1.03,-20),(.24,1.01,-10),(.42,.96,6)]):
            o=ball(.24,c,(x,-.50,z),s.h,(.75,.75,1.0));o.rotation_euler=(rad(-20),rad(a),0)
        for x,y in((-.25,-.1),(.1,-.2),(.3,.15),(-.1,.3)):
            o=ball(.3,c,(x,y,1.2),s.h,(1,1.1,.5));o.rotation_euler=(rad(-12),rad(x*30),0)
    def h_bob(s,c): s.shell(.72,c,lambda v:v.z>.50 or(v.y>-.30 and v.z>-.85),z=.56,sc=(1.03,1.05,1),dz=.012)
    def h_cap(s,c):
        s.shell(.69,c,lambda v:v.z>.25,z=.60,sc=(1,1.03,.9));cyl(.5,.08,c,(0,-.62,.80),s.h);cyl(.1,.08,c,(0,0,1.27),s.h)
    def h_kopiah(s,c):
        link(lathe([(0,.40),(.60,.40),(.64,.36),(.70,0),(.66,-.02),(.655,0)],40),mat(c,rough=.5),(0,0,.86),par=s.h)
        s.shell(.675,'#a7a29c',lambda v:v.y>.1 and -.35<v.z<.5,z=.62,th=.05)
    def h_tudung(s,c):
        s.shell(.70,c,lambda v:not(v.y<-.35 and (v.x/.70)**2+((v.z-.02)/.80)**2<1),z=.56,sc=(1.03,1.08,1.05),th=.09)
        link(lathe([(.60,.12),(.80,-.04),(1.0,-.30),(1.06,-.58),(1.0,-.60),(.9,-.3)],40),mat(c),par=s.h,scale=(1,.74,1))
    def h_helmet(s,c): s.shell(.76,c,lambda v:v.z>.30 or(v.y>-.15 and v.z>-.6),z=.56,sc=(1,1.05,1))
    def face(s,ex):
        if ex!=s.ex:s.ex=ex;s.head.material_slots[0].material=imat(face(s.who,ex))
    def pose(s,la=0,ra=0,ll=0,rl=0,head=0,nod=0,lean=0,bob=0,tw=0,lo=0,ro=0):
        s.arms[1].rotation_euler=(rad(-la),rad(-lo),0);s.arms[0].rotation_euler=(rad(-ra),rad(ro),0)   # la = figure's left (+X)
        s.legs[1].rotation_euler.x=rad(-ll);s.legs[0].rotation_euler.x=rad(-rl)
        s.h.rotation_euler=(rad(nod),0,rad(head));s.b.rotation_euler=(rad(lean),0,0);s.b.location.z=bob;s.t.rotation_euler.z=rad(tw)
    def walk(s,t,sp=1.6,amp=30,**k):
        a=sin(2*pi*sp*t);kw=dict(la=-a*amp*.9,ra=a*amp*.9,ll=a*amp,rl=-a*amp,bob=.07*abs(cos(2*pi*sp*t)),tw=a*4);kw.update(k);s.pose(**kw)
    def at(s,x=None,y=None,rz=None,z=None):
        if x is not None:s.r.location.x=x
        if y is not None:s.r.location.y=y
        if z is not None:s.r.location.z=z
        if rz is not None:s.r.rotation_euler.z=rad(rz)
def hero(**k):return Fig('hero','#e8573f','#27406b','hoodie','short',**k)
def pakcik(**k):return Fig('pakcik','#f4f1ea','#4a4f58','apron','kopiah',hc='#f7f5ef',**k)
def makf(**k):return Fig('mak','#3f9c8f','#3f9c8f','kurung','tudung',hc='#e8a7b4',**k)
PAL=['#2f6fb5','#3f9c57','#7a4fa0','#d9822b','#5b6673','#1f8a99','#a8324a','#cdbf9a','#37474f']
def extra(i,**k):
    r=random.Random(i*7+1);hs=['short','bob','cap','tudung','short','helmet','tudung','bob'][i%8]
    hc={'short':'#2a1c14','bob':r.choice(['#1b1412','#5a3420']),'cap':r.choice(PAL),'tudung':r.choice(['#d8c7e8','#f1e3c6','#8fb7d9','#c65b7c','#44546a']),'helmet':r.choice(['#d33','#ddd','#224'] and ['#cc3333','#dddddd','#222244'])}[hs]
    return Fig('ex%d'%(i%3),r.choice(PAL),r.choice(['#22262e','#5a4a3a','#33507a','#6b6f75']),r.choice(['shirt','suit','shirt','kurung'] if hs!='tudung' else['kurung']),hs,hc,**k)

# ---------- props ----------
def phone(f,hand=1,ear=False):
    q=1 if hand else -1;e=empty((-q*.16 if ear else 0,-.12,0),f.hands[hand]);e.rotation_euler=(rad(-8),0,rad(-90*q) if ear else 0)
    box(.42,.09,.78,'#15171c',(0,0,-.1),e);panel(.36,.68,mat('#bfe3ff',emit=1.2),(0,.05,-.05),e,(0,0,pi));return e
def suitcase(par,loc,c='#8a5a33'):
    e=empty(loc,par);box(1.3,.5,.95,c,(0,0,-1.05),e,bev=.07)
    for x in(-.38,.38):box(.12,.54,.97,'#5d3a1f',(x,0,-1.06),e)
    tube([(-.22,0,-.12),(-.18,0,.08),(.18,0,.08),(.22,0,-.12)],.06,'#5d3a1f',e);return e
def teh(par,loc,s=1):
    e=empty(loc,par);e.scale=(s,)*3
    link(lathe([(0,0),(.25,0),(.27,.03),(.33,.8),(.30,.8),(.25,.06),(0,.06)],24),mat('#ffffff',rough=.05,alpha=.28),par=e)
    cyl(.255,.55,'#c9813f',(0,0,.06),e,r2=.29,rough=.3);cyl(.292,.15,'#f3dcb8',(0,0,.60),e,r2=.30,rough=.6);return e
WIN=['#ffcf70','#ffd98f','#ffb84d']
def building(x,y,w,d,floors,c,lit=.5,seed=0,back=False,z0=0,emit=2.2,day=False):
    r=random.Random(seed);e=empty((x,y,z0));col=mat(c);wins=[];H=2.0;fy=(1 if back else -1)
    for f in range(floors):
        z=f*H
        off=(f%2)*1
        box(w,d,1.0,col,(0,0,z),e,bev=.03)
        # brick seams on the front as inset thin joints
        k=-w/2+(1 if off else 2)
        while k<w/2-.2:
            box(.045,.05,1.0,'#20242b',(k,fy*(d/2+.0),z),e,bev=0,rough=.8);k+=2
        box(w-.1,d-.1,1.0,col,(0,0,z+1),e,bev=.02)
        n=max(1,int(w//2))
        for i in range(n):
            wx=(i-(n-1)/2)*(w/n);on=r.random()<lit
            box(1.35,.16,.94,'#e9e6de' if seed%2 else '#30363f',(wx,fy*(d/2),z+1.02),e,bev=.03)
            m=mat(r.choice(WIN),emit=emit) if on else mat('#7fb4d6' if day else '#26364f',rough=.08)
            o=box(1.1,.12,.70,m,(wx,fy*(d/2+.05),z+1.14),e,bev=.02);wins.append((o,r.random(),m))
    box(w+.2,d+.2,.4,col,(0,0,floors*H),e);studgrid(int(w),int(d),col,(0,0,floors*H+.38),e)
    return wins
def towers(x,y,s=1.0,emit=2.0,gap=9):
    e=empty((x,y,0));e.scale=(s,)*3;wh=mat('#c9d2da',rough=.18);wn=mat('#ffe0a0',emit=emit);gl=mat('#5f7f99',rough=.08)
    for q in(-1,1):
        z=0
        for r_,n in((3.0,14),(2.55,4),(2.05,3),(1.5,2),(.95,2)):
            for i in range(n):
                cyl(r_,1.0,wh,(q*gap/2,0,z),e,seg=16);cyl(r_-.12,.55,wn if (i+int(r_*3))%3 else gl,(q*gap/2,0,z+1.0),e,seg=16,b=.01);z+=1.55
            z-=.05
        cyl(.5,1.4,wh,(q*gap/2,0,z),e,r2=.15);cyl(.09,4.5,wh,(q*gap/2,0,z+1.2),e);ball(.28,'#e8edf1',(q*gap/2,0,z+3),e)
    box(gap-5.4,1.3,1.1,wh,(0,0,12.6),e);box(gap-5.4,1.36,.45,wn,(0,0,12.9),e)
    for q in(-1,1):tube([(0,0,12.6),(q*.8,0,10.5),(q*1.6,0,8.6)],.12,wh,e)
def ground(c='#6b7078',nx=50,ny=50,cy=10,wet=False,studs=True):
    rgh=.08 if wet else .3
    box(nx,ny,.4,mat(c,rough=rgh),(0,cy,-.4),bev=0)
    if studs:studgrid(nx,ny,mat(c,rough=rgh),(0.5,cy+.5,-.02),r=.3,h=.17,seg=10)
def lamp(x,y,h=8,on=True,q=1):
    e=empty((x,y,0));cyl(.4,.3,'#2b2f36',(0,0,0),e);cyl(.13,h,'#2b2f36',(0,0,0),e);box(1.6,.3,.2,'#2b2f36',(q*.7,0,h),e)
    cyl(.32,.25,mat('#ffd58a',emit=9 if on else 0),(q*1.3,0,h-.25),e)
    if on:point((x+q*1.3,y,h-.6),350,'#ffc77a',.3)
def tree(x,y,s=1):
    e=empty((x,y,0));e.scale=(s,)*3;cyl(.35,2.6,'#6a4426',(0,0,0),e)
    for z,r_ in((2.4,1.7),(3.3,1.4),(4.2,.9)):
        cyl(r_,.9,'#3d8f45',(0,0,z),e,seg=10);
        for a in range(6):cyl(.24,.18,'#3d8f45',(r_*.65*cos(a),r_*.65*sin(a),z+.88),e,seg=10)
def point(loc,p,c='#ffffff',r=.5):
    l=bpy.data.lights.new('p','POINT');l.energy=p;l.color=lin(c)[:3];l.shadow_soft_size=r
    o=bpy.data.objects.new('p',l);S.collection.objects.link(o);o.location=loc;return o
def area(loc,tgt,p,c='#ffffff',size=6):
    l=bpy.data.lights.new('a','AREA');l.energy=p;l.color=lin(c)[:3];l.size=size
    o=bpy.data.objects.new('a',l);S.collection.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
def sun(rx,rz,p,c='#fff2dd',ang=3):
    l=bpy.data.lights.new('s','SUN');l.energy=p;l.color=lin(c)[:3];l.angle=rad(ang)
    o=bpy.data.objects.new('s',l);S.collection.objects.link(o);o.rotation_euler=(rad(rx),0,rad(rz));return o
def world(top,bot,st=1):
    w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;nt=w.node_tree
    bg=next((n for n in nt.nodes if n.type=='BACKGROUND'),None) or nt.nodes.new('ShaderNodeBackground')
    out=next((n for n in nt.nodes if n.type=='OUTPUT_WORLD'),None) or nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(bg.outputs[0],out.inputs[0])
    tc=nt.nodes.new('ShaderNodeTexCoord');sx=nt.nodes.new('ShaderNodeSeparateXYZ');cr=nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'],sx.inputs[0]);nt.links.new(sx.outputs['Z'],cr.inputs[0]);nt.links.new(cr.outputs[0],bg.inputs[0])
    cr.color_ramp.elements[0].color=lin(bot);cr.color_ramp.elements[1].color=lin(top);cr.color_ramp.elements[1].position=.55
    bg.inputs[1].default_value=st
CAM=None
def camera():
    global CAM
    c=bpy.data.cameras.new('c');c.sensor_fit='VERTICAL';c.sensor_height=36;c.dof.use_dof=True;c.clip_end=500
    CAM=bpy.data.objects.new('c',c);S.collection.objects.link(CAM);S.camera=CAM
def cam(loc,tgt,lens=50,focus=None,f=.11):
    CAM.location=loc;d=Vector(tgt)-Vector(loc);CAM.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    CAM.data.lens=lens;CAM.data.dof.focus_distance=(Vector(focus or tgt)-Vector(loc)).length;CAM.data.dof.aperture_fstop=f
def mix(a,b,t):
    t=max(0,min(1,t));t=t*t*(3-2*t)
    return a+(b-a)*t if not isinstance(a,tuple) else tuple(x+(y-x)*t for x,y in zip(a,b))
def blinky(base,t,off=0):
    return base+'-b' if ((t+off)%2.7)<.17 else base
class Rain:
    def __init__(s,n,x,y,top=16,seed=1):
        r=random.Random(seed);s.top=top;m=mat('#9cc8ea',rough=.1,emit=.35)
        s.d=[(cyl(.028,.75,m,seg=6),r.uniform(*x),r.uniform(*y),r.uniform(0,top)) for _ in range(n)]
    def go(s,t):
        for o,x,y,p in s.d:o.location=(x,y,(p-t*21)%s.top)

# ---------- sets ----------
def city(night=True,lit=.55,day=False,back=False,wet=False):
    ground('#59616b',46,40,10,wet=wet)
    W_=[];e=2.2 if night else 0
    spec=[(-13,17,8,6,9,'#a34a3c'),(13,17,8,6,8,'#3f7a8c'),(-13,8,7,7,6,'#d8b26a'),(13.5,8,7,7,7,'#8c5a86'),(-21,26,9,6,13,'#5c6f86'),(21,26,9,6,14,'#a3806a')]
    for i,(x,y,w,d,f,c) in enumerate(spec):W_+=building(x,y,w,d,f,c,lit,seed=i+3,emit=e or 1,day=day)
    towers(0,34,1.25,2.0 if night else .0)
    return W_
def dusk():world('#1b2550','#e08a5a',.55)
def nightw():world('#070c1f','#24345f',.7)
def dayw():world('#3d8fe0','#b9dcf5',.9)

def sh_crowd(final=False):
    dusk() if not final else nightw();wins=city(True,.5);camera()
    a=hero();area((4,-11,11),(0,0,3),1500,'#ffd9b0' ,5);area((-9,6,9),(0,0,3),900,'#6f9cff',4)
    lamp(-6.4,4);lamp(6.4,4,q=-1);lamp(-6.4,-2);lamp(6.4,-2,q=-1)
    off=mat('#26364f',rough=.08)
    ppl=[]
    R=random.Random(5)
    if not final:
        for i in range(17):
            d=1 if i%2 else -1;y=[-2.6,-1.8,2.0,3.2,4.6,6.0,7.4][i%7];ppl.append((extra(i),d,y,R.uniform(-13,13),R.uniform(3.2,4.6)))
        def go(t,D):
            for f,d,y,x0,sp in ppl:
                x=(x0+d*sp*t+14)%28-14;f.at(x,y,90*d);f.walk(t+x0,1.7,head=0);f.face('neutral')
            a.at(0,0,0);a.pose(head=mix(-28,24,(t-.8)/1.6),la=4,ra=4);a.face(blinky('neutral',t,.7))
            cam((0,mix(-17,-13.4,t/D),mix(6.4,4.8,t/D)),(0,0,mix(6.2,5.0,t/D)),38,(0,0,4),.14)
    else:
        pk=pakcik(loc=(4.1,3.2,0),rz=-35);hold=teh(pk.hands[0],(0,0,0),.9)
        for i in range(8):
            d=1 if i%2 else -1;ppl.append((extra(i+2),d,[4.8,6.2,7.4][i%3],R.uniform(-13,13),R.uniform(1.6,2.4)))
        def go(t,D):
            for f,d,y,x0,sp in ppl:
                x=(x0+d*sp*t+14)%28-14;f.at(x,y,90*d);f.walk(t+x0,1.1);f.face('smile')
            for o,r_,m in wins:o.material_slots[0].material=m if m.name!=off.name and r_<.25+t/4.2 else(m if m.name==off.name and r_<1 and False else off)
            tw=2.3
            if t<tw:a.at(-1.0+1.0*t/tw,mix(5.0,-.2,t/tw) if False else 3.9-4.1*t/tw,0);a.walk(t,1.6)
            else:a.at(0,-.2,0);wv=(t>tw+.5 and t<tw+2.2);a.pose(la=0,ra=(150+16*sin(t*13)) if wv else 0,ro=-12 if wv else 0,head=mix(0,34,(t-tw)/.4) if t<tw+2.2 else mix(34,0,(t-tw-2.2)/.5))
            a.face('grin' if t>tw+.3 else blinky('smile',t))
            pk.face('grin' if t>2 else 'smile');pk.pose(ra=62,la=(150+16*sin(t*12+1)) if 2.2<t<5 else 10,lo=-12 if 2.2<t<5 else 0,head=-10)
            hold.rotation_euler=(rad(-48+62),0,0)
            k=t/D;cam((mix(1.4,0,k),mix(-12.5,-18.5,k),mix(3.6,7.2,k)),(mix(.7,.4,k),0,mix(3.9,8.0,k)),38,(0,0,4),.14)
    return go
def sh_alone():
    dusk();city(True,.5);camera();a=hero();area((4,-9,9),(0,0,4),900,'#ffd9b0',4);area((-7,5,7),(0,0,4),800,'#6f9cff',3)
    lamp(-6.4,4);lamp(6.4,4,q=-1);P=[(extra(i),1 if i%2 else -1,y,x) for i,(x,y) in enumerate([(-9,-2.4),(8,2.2),(-3,2.4),(5,3.2),(-13,2.0),(14,4.0),(0,4.2)])]
    def go(t,D):
        for f,d,y,x0 in P:x=(x0+d*5.6*t+15)%30-15;f.at(x,y,90*d);f.walk(t+x0,2.1);f.face('neutral')
        a.at(0,0,0);a.pose(head=mix(20,0,(t-.5)/.6),nod=mix(0,14,(t-1.3)/.6));a.face(blinky('sad' if t>.9 else 'neutral',t,1.2))
        cam((.8,mix(-7.4,-6.4,t/D),4.7),(0,0,4.15),50,(0,-.6,4.1),.10)
    return go
def sh_arrive():
    world('#7fb7e8','#ffc890',.8);city(False,.0,day=True);camera();a=hero();sun(52,-38,3.4,'#ffd7a0');area((-6,-10,8),(0,0,3),500,'#bfd8ff',5)
    e=empty((3.8,5.5,0));  # bas
    box(8,3.4,3.6,'#d23b32',(0,0,.8),e,bev=.12);box(8.04,3.44,.5,'#f4f1ea',(0,0,1.9),e)
    for i in range(4):box(1.5,.1,1.3,mat('#a9d4ee',rough=.06),(-2.9+i*1.9,-1.72,2.6),e)
    for x in(-2.5,2.5):cyl(.75,.5,'#1c1e22',(x,-1.5,.75),e,(pi/2,0,0));cyl(.4,.1,'#c9ced4',(x,-1.98,.75),e,(pi/2,0,0))
    studgrid(7,3,'#d23b32',(0,0,4.38),e);tree(-7,4);tree(-8.4,-.5,.9)
    sc=suitcase(a.hands[0],(0,0,-.15));P=[(extra(i),1 if i%2 else -1,y,x) for i,(x,y) in enumerate([(-9,2.4),(8,3.0),(-2,9),(6,9.6)])]
    def go(t,D):
        e.location.x=3.8+max(0,t-1.0)**2*1.6
        for f,d,y,x0 in P:x=(x0+d*2.6*t+15)%30-15;f.at(x,y,90*d);f.walk(t+x0,1.5);f.face('neutral')
        w=2.3
        if t<w:a.at(1.6-1.6*t/w,2.6-3.4*t/w,8);a.walk(t,1.5,ra=6);fz=0
        else:a.at(0,-.8,0);a.pose(ra=0,head=mix(0,22,(t-w)/.5),nod=mix(0,-16,(t-w)/.5))
        sc.rotation_euler.x=rad(-48)+a.arms[0].rotation_euler.x*-1
        a.face(blinky('smile',t,.4) if t<w+.2 else 'grin' if t>w+.9 else 'wow')
        cam((mix(-2.6,-1.4,t/D),mix(-11.5,-10.2,t/D),mix(2.0,2.6,t/D)),(0,0,mix(3.6,4.4,t/D)),40,(0,-.8,3.6),.13)
    return go
def sh_call1():
    dusk();city(True,.45);camera();a=hero();area((3,-8,8),(0,0,4),650,'#ffd0a0',4);area((-6,4,7),(0,0,4),900,'#6f9cff',3);phone(a,1,True);lamp(-6.4,4);lamp(6.4,4,q=-1)
    def go(t,D):
        a.at(0,0,14);done=t>1.55
        a.pose(la=mix(138,70,(t-1.55)/.25),lo=mix(7,0,(t-1.55)/.25),head=mix(-6,0,(t-1.5)/.3),nod=mix(0,18,(t-1.55)/.35))
        a.face('sad' if done else('talk' if int(t*6)%2==0 and .3<t<1.4 else 'smile'))
        cam((-.6,mix(-7.2,-6.6,t/D),4.6),(.1,0,4.1),50,(0,-.6,4.1),.10)
    return go
def carriage():
    world('#0a1224','#22345a',.5)
    box(30,12,.3,'#8d949c',(0,0,-.3),bev=0);wall='#e4e7e6'
    for x in range(-15,16,5):box(1.6,.62,10.5,wall,(x,3.2,0),bev=.05)
    box(30,.5,2.9,wall,(0,3.2,0),bev=.05);box(30,.5,2.6,wall,(0,3.2,7.6),bev=.05);box(30,.54,.4,'#c8372d',(0,3.2,2.2))
    studgrid(30,1,'#e4e7e6',(0,3.1,2.86));panel(30,5,mat('#a8c8e8',rough=.03,alpha=.12),(0,3.15,2.8))
    box(30,12,.3,'#d8dcdc',(0,0,10.2),bev=0)
    for x in(-5,0,5):box(3.2,.7,.12,mat('#fff6e0',emit=6),(x,0,10.05))
    area((0,-2,9.8),(0,0,0),420,'#fff1d6',9);area((0,-9,6),(0,0,3.5),420,'#dfe9ff',5)
    cyl(.09,30,'#e0b437',(-15,.9,7.6),rot=(0,pi/2,0));st=[]
    for i in range(12):
        p=empty((-8.25+i*1.5,.9,7.6));st.append(p);box(.12,.05,.8,'#30343a',(0,0,-.85),p);tube([(.26*cos(g*pi/3),0,-1.1+.26*sin(g*pi/3)) for g in range(6)],.055,'#e0b437',p,cyc=True)
    bl=[];R=random.Random(2)
    for i in range(16):
        h=R.randint(4,8);e=empty((i*5-40,14+R.uniform(0,6),0));box(4,3,h*1.3,R.choice(['#3f5878','#6b4a5e','#4d6b66','#7a6248']),(0,0,0),e)
        for zz in range(h):
            for xx in(-1.2,0,1.2):
                if R.random()<.6:box(.7,.1,.6,mat(R.choice(WIN),emit=2.4),(xx,-1.52,zz*1.3+.4),e,bev=0)
        bl.append((e,i*5))
    def mv(t):
        for e,x in bl:e.location.x=(x-t*17)%80-40
        for i,p in enumerate(st):p.rotation_euler.y=.16*sin(t*3.4+i*.15)
    return mv
def sh_train(close=False):
    mv=carriage();camera();a=hero(loc=(0,.3,0));P=[]
    L=[(-2.35,.5,70),(2.35,.4,-80),(-4.6,.7,20),(4.6,.6,-20),(-1.35,2.1,150),(1.35,2.1,185)]
    if not close:L+=[(-2.6,-3.6,185),(2.7,-3.9,170)]
    for i,(x,y,r_) in enumerate(L):
        f=extra(i+1,loc=(x,y,0),rz=r_);P.append(f);
        if i in(0,1,2,3):phone(f,1)
    def go(t,D):
        mv(t);sw=2.6*sin(t*3.4)
        for i,f in enumerate(P):
            f.b.rotation_euler=(0,0,0);f.pose(la=74 if i<4 else 0,nod=20 if i<4 else 4,bob=.03*abs(sin(t*9+i)));f.b.rotation_euler.y=rad(sw*(.8+.1*i));f.face('neutral')
        if close:a.pose(ra=0,head=mix(-32,30,(t-.2)/1.1) if t<1.5 else mix(30,0,(t-1.5)/.4),nod=mix(0,18,(t-1.6)/.4),bob=.02*abs(sin(t*9)));a.face(blinky('sad' if t>1.4 else 'neutral',t,1.0))
        else:a.pose(ra=0,la=0,bob=.02*abs(sin(t*9)),head=8*sin(t));a.face(blinky('neutral',t))
        a.b.rotation_euler.y=rad(sw)
        if close:cam((mix(-.5,.3,t/D),mix(-6.4,-5.7,t/D),4.5),(0,.3,4.1),50,(0,-.3,4.1),.10)
        else:cam((mix(-1.2,.8,t/D),mix(-13,-12,t/D),5.0),(0,0,4.7),44,(0,-.2,4),.13)
    return go
def stall(day=False):
    wood='#a56a38'
    for i in range(6):brick(2,1,1.0,['#c8372d','#f4f1ea'][i%2],(-5+i*2,0,0),studs=False);brick(2,1,1.0,['#f4f1ea','#c8372d'][i%2],(-5+i*2,0,1.0),studs=False)
    box(12.6,1.8,.3,wood,(0,0,2.0));
    for x in(-5.9,5.9):
        box(.4,.4,8.6,'#6a4426',(x,-.6,0));box(.4,.4,8.6,'#6a4426',(x,4.4,0))
    for i in range(13):box(1.0,6.6,.22,['#c8372d','#f4f1ea'][i%2],(-6+i,1.5,8.7),rot=(rad(8),0,0));cyl(.5,.2,['#c8372d','#f4f1ea'][i%2],(-6+i,-1.72,8.05),rot=(pi/2,0,0))
    sg=imat(sign('warung',['WARUNG PAKCIK'],'#1f5c4d','#ffe9b0',150,1400,240),emit=.5 if not day else .1)
    box(7.6,.2,1.45,'#6a4426',(0,-1.95,6.55));panel(7.3,1.25,sg,(0,-2.07,6.65))
    box(12,.3,8.4,'#7b5230',(0,4.6,0));
    for z in(3.6,5.3):
        box(10,.9,.18,wood,(0,4.1,z));R=random.Random(int(z*10))
        for i in range(13):
            x=-4.6+i*.76;cc=R.choice(['#c8372d','#e0b437','#3f9c57','#2f6fb5','#d9822b','#f4f1ea'])
            cyl(.24,.62,cc,(x,4.05,z+.18),seg=14);cyl(.12,.25,'#f4f1ea',(x,4.05,z+.78),seg=10)
    b=[]
    for i in range(7):
        x=-4.8+i*1.6;z=6.3 if abs(x)>3.9 else 6.2;ball(.2,'#ffd27a',(x,-.9 if False else .6,6.35-.0),emit=0.4 if day else 14)
    if not day:
        point((-2.2,.3,5.9),330,'#ffb765',.4);point((2.4,.3,5.9),330,'#ffb765',.4);point((0,2.6,6.6),260,'#ffb765',.5)
    for x in(-3.2,3.2):cyl(.62,.25,'#c8372d',(x,-2.2,1.25));cyl(.14,1.3,'#9aa0a6',(x,-2.2,0))
    e=empty((3.7,.2,2.3));cyl(.55,.9,'#c9ced4',(0,0,0),e,rough=.12);cyl(.58,.12,'#aeb4ba',(0,0,.9),e);tube([(.5,0,.3),(.9,0,.5),(1.05,0,.85)],.09,'#c9ced4',e)
    for x in(-4.3,-3.7):teh(None,(x,.1,2.3),.8)
def sh_rain():
    nightw();ground('#4a525d',46,40,6,wet=True);stall();building(-13,11,8,6,8,'#5c6f86',.4,4);building(13,11,8,6,7,'#a34a3c',.4,5);building(0,16,9,5,9,'#6d5a80',.4,6)
    camera();a=hero();pk=pakcik(loc=(1.2,2.0,0));r=Rain(420,(-9,9),(-13,-2.2),15);lamp(-8,-4)
    area((-7,-12,9),(0,-3,3),700,'#7fa6ff',4);area((5,-13,6),(0,-4,3),260,'#9fc0ff',4)
    def go(t,D):
        r.go(t);k=min(1,t/3.6);a.at(-3.4+2.2*k,-9.0+5.6*k,180-20)
        if t<3.6:a.walk(t,1.7,28,nod=20)
        else:a.pose(nod=mix(20,-6,(t-3.6)/.4))
        a.face('sad');pk.pose(ra=40,la=30,head=mix(0,-28,(t-2.6)/.5));pk.face(blinky('smile',t))
        cam((mix(-1.6,-.4,t/D),mix(-21,-17,t/D),mix(5.6,4.6,t/D)),(0,-2,mix(4.7,4.5,t/D)),44,(-1,-3.5,3.5),.16)
    return go
def sh_warung():
    nightw();ground('#4a525d',46,40,6,wet=True);stall();camera();a=hero(loc=(-1.75,-2.3,0),rz=162);pk=pakcik(loc=(1.0,1.9,0),rz=-14)
    r=Rain(110,(-9,9),(-9,-3.9),15);area((4,-9,8),(0,0,3.5),380,'#ffd0a0',4);g=teh(None,(0,0,0),.95)
    q=T(26.84)-T(23.55)
    def go(t,D):
        r.go(t);k=mix(0,1,(t-.25)/.75)
        lift=.5*sin(pi*min(1,max(0,(t-.25)/.75)));g.location=(mix(1.1,-.6,k),mix(.45,-.35,k),2.31+lift)
        reach=sin(pi*min(1,max(0,t/1.6)))
        pk.pose(ra=62+8*reach,la=mix(40,18,t),lean=9*reach,head=-14,nod=6)
        pk.face('talk' if q<t<q+1.1 and int(t*6)%2==0 else('smile' if t<q else blinky('smile',t)))
        a.pose(nod=mix(14,-4,(t-q)/.3),ra=20,la=20,head=mix(0,-8,(t-q)/.3));a.face('neutral')
        cam((mix(-2.9,-2.4,t/D),mix(-10.6,-9.2,t/D),5.0),(.1,0,mix(4.35,4.3,t/D)),46,(1.0,1.4,4.2),.12)
    return go
def sh_name():
    nightw();ground('#4a525d',46,40,-8,wet=True);camera();a=hero(loc=(0,-2.4,0),rz=180)
    for i,(x,y,w,f,c) in enumerate([(-8,-16,8,8,'#a34a3c'),(1,-19,8,10,'#3f7a8c'),(10,-16,8,7,'#8c5a86')]):building(x,y,w,5,f,c,.55,i+9,back=True)
    box(12.6,1.8,.3,'#a56a38',(0,0,2.0));g=teh(None,(.9,-.35,2.3),.95);r=Rain(230,(-9,9),(-12,-4.2),15)
    area((3,4,7),(0,-2,4),520,'#ffbd74',3);area((-4,-7,7),(0,-2,4),700,'#7fa6ff',3);point((-2,-.4,6.5),160,'#ffb765')
    t1=T(28.53)-cutT(28.2);t2=T(29.36)-cutT(28.2);te=T(30.36)-cutT(28.2)
    def go(t,D):
        r.go(t);talk=t1<t<t1+.4 or t2<t<te-.15
        a.pose(nod=mix(8,-3,(t)/.4),head=6*sin(t*1.3),la=16,ra=16)
        a.face('wow' if t<t1-.05 else('talk' if talk and int(t*6)%2==0 else('grin' if t>te else 'smile')))
        cam((.5,mix(4.9,3.9,t/D),4.55),(0,-2.4,4.05),50,(0,-1.8,4.1),.10)
    return go
def sh_nextday():
    dayw();ground('#7d8790',46,40,6);stall(True);building(-13,11,8,6,6,'#5c6f86',0,4,day=True);building(13,11,8,6,7,'#d8b26a',0,5,day=True);tree(-8,-1.5);tree(8.6,0,1.1)
    sun(48,-32,3.6);camera();a=hero();pk=pakcik(loc=(1.3,1.9,0),rz=-20);area((-2,-9,6),(0,2,4),500,'#fff0d8',5);ex=extra(3,loc=(4.0,-2.4,0),rz=170)
    s=T(33.9)-cutT(30.45)
    def go(t,D):
        k=min(1,t/3.0);a.at(-4.6+2.6*k,-5.8+3.0*k,122 if k<1 else 158)
        if k<1:a.walk(t,1.7)
        else:a.pose(head=-6)
        a.face('smile');ex.pose(la=30,nod=8);ex.face('smile')
        pk.pose(la=(148+16*sin(t*13)) if t>s-.5 else 30,lo=-12 if t>s-.5 else 0,ra=34,head=mix(20,-22,(t-1.2)/.5));pk.face('grin' if t>s-.6 else blinky('neutral',t))
        cam((mix(-2.6,-1.6,t/D),mix(-16.5,-11.2,t/D),mix(5.4,5.0,t/D)),(mix(-1.0,-.1,t/D),0,4.5),44,(mix(-2,1.3,(t-2)/1),mix(-3,1.4,(t-2)/1),4),.14)
    return go
def sh_remember():
    dayw();ground('#7d8790',46,40,6);stall(True);sun(48,-32,3.0);camera();pk=pakcik(loc=(0,1.9,0),rz=-6);area((-3,-6,6),(0,2,4),520,'#fff0d8',4);g=teh(pk.hands[0],(0,0,0),.95)
    a=hero(loc=(-2.0,-2.2,0),rz=168)
    w=[T(35.02)-T(34.75),T(35.84)-T(34.75),T(36.08)-T(34.75),T(37.36)-T(34.75)]
    def go(t,D):
        talk=w[0]<t<w[1] or w[2]<t<w[3];up=mix(30,88,(t-.7)/.4)
        pk.pose(ra=up,la=(150+14*sin(t*13)) if t<1.1 else mix(150,24,(t-1.1)/.3),lo=-12 if t<1.1 else 0,head=-6+4*sin(t*2),nod=2,bob=.05*abs(sin(t*6)) if talk else 0)
        g.rotation_euler=(rad(-48+up),0,0);pk.face('talk' if talk and int(t*6)%2 else 'grin')
        a.pose(nod=0);a.face('smile')
        cam((-.6,mix(-7.4,-6.2,t/D),4.7),(-.1,1.4,4.2),50,(0,1.2,4.2),.10)
    return go
def sh_roof():
    nightw();camera();a=hero(loc=(-.6,0,0),rz=20)
    box(22,8,.4,'#6b7078',(0,1,-.4));studgrid(22,8,'#6b7078',(0,1,-.02))
    for i in range(11):brick(2,1,1.2,['#a34a3c','#96402f'][i%2],(-10+i*2,3.4,0))
    towers(3.5,34,1.0,2.4);
    for i,(x,y,w,f,c) in enumerate([(-9,22,8,9,'#5c6f86'),(-17,27,9,13,'#8c5a86'),(14,24,8,8,'#a3806a'),(-1,20,6,4,'#3f7a8c')]):building(x,y,w,5,f,c,.6,i+20,z0=-6)
    R=random.Random(4)
    for i in range(45):ball(.05,'#ffffff',(R.uniform(-28,28),60,R.uniform(14,42)),emit=8)
    ball(2.2,'#fff3cf',(-9,58,30),emit=2.5)
    phone(a,1,True);cyl(.5,.9,'#d9822b',(3.2,1.8,0));tree(4.4,2.2,.55)
    area((4,-9,7),(0,0,3.5),700,'#ffcf9a',4);area((-6,4,7),(0,0,4),800,'#6f9cff',3)
    tl=T(41.12)-cutT(37.55)
    def go(t,D):
        a.pose(la=mix(20,138,t/.6),lo=mix(0,7,t/.6),ra=6,head=mix(0,-5,t),nod=mix(6,-6,(t-tl+.4)/.6),bob=0)
        a.face('grin' if t>tl+.6 else blinky('smile' if t>1.4 else 'neutral',t))
        cam((mix(-2.4,-1.0,t/D),mix(-12.5,-9.4,t/D),mix(4.4,4.4,t/D)),(.5,0,mix(5.2,4.7,t/D)),42,(-.4,-.5,4),.14)
    return go
def sh_mak():
    nightw();camera();m=makf(rz=-14);phone(m,1,True)
    for i in range(9):box(14,.3,.98,['#9a6236','#8d5830'][i%2],(0,3,i),bev=.05)
    box(20,14,.3,'#7b4e2a',(0,0,-.3),bev=0)
    box(3.0,.2,3.0,'#5a3a20',(-2.6,2.8,3.6));box(2.6,.24,2.6,mat('#14224a',rough=.2,emit=.6),(-2.6,2.78,3.8));box(.14,.3,2.6,'#5a3a20',(-2.6,2.76,3.8));box(2.6,.3,.14,'#5a3a20',(-2.6,2.76,5.0))
    ball(.28,'#fff3cf',(-1.95,2.66,5.75),emit=4,scale=(1,.2,1))
    # bingkai gambar NAMA
    p=TX+'/frame.png';f=Image.open(face('hero','grin')).crop((764,0,1284,520));im=Image.new('RGB',(520,640),'#9fd0e8');im.paste(f,(0,110));d=ImageDraw.Draw(im);d.rounded_rectangle([0,60,520,200],60,fill='#1b1412');d.rectangle([0,600,520,640],fill='#e8573f');im.save(p)
    box(1.75,.16,2.1,'#e0b437',(2.4,2.78,4.1));panel(1.45,1.8,imat(p),(2.4,2.68,4.25))
    box(2.4,1.6,.25,'#6a4426',(3.4,1.4,2.2));box(.3,.3,2.2,'#6a4426',(3.4,1.4,0));cyl(.4,.7,'#3f7a8c',(3.3,1.2,2.45));cyl(.75,.8,mat('#ffd9a0',emit=3.5),(3.3,1.2,3.2),r2=.42)
    point((3.0,.2,4.0),260,'#ffb765',.5);area((-4,-8,7),(0,0,4),520,'#ffd9b0',4)
    def go(t,D):
        m.pose(la=138,lo=7,ra=mix(8,64,(t-.5)/.4),head=mix(4,-6,t),nod=4*sin(t*3));m.face('grin' if t>.75 else blinky('smile',t,2.4))
        cam((.3,mix(-8.6,-7.6,t/D),4.6),(.35,0,4.2),48,(0,-.6,4.1),.11)
    return go
BUILD=dict(crowd=sh_crowd,alone=sh_alone,arrive=sh_arrive,call1=sh_call1,train=sh_train,trainclose=lambda:sh_train(True),rain=sh_rain,warung=sh_warung,name=sh_name,nextday=sh_nextday,remember=sh_remember,roof=sh_roof,mak=sh_mak,final=lambda:sh_crowd(True))
def setup(rx,ry,sa):
    S.render.engine='CYCLES';c=S.cycles;c.samples=sa;c.use_denoising=True;c.use_adaptive_sampling=True;c.adaptive_threshold=.05
    c.max_bounces=4;c.diffuse_bounces=2;c.glossy_bounces=2;c.transmission_bounces=2;c.transparent_max_bounces=6;c.sample_clamp_indirect=4;c.caustics_reflective=c.caustics_refractive=False
    S.render.resolution_x=rx;S.render.resolution_y=ry;S.render.resolution_percentage=100;S.render.use_persistent_data=True;S.render.image_settings.file_format='PNG'
    S.view_settings.view_transform='AgX'
    try:S.view_settings.look='AgX - Medium High Contrast'
    except Exception as e:print(e)
def frames():
    o=[]
    n=round(END*FPS)
    for i in range(n):
        t=i/FPS+1e-4
        for s,a,b in SHOTS:
            if a<=t<b:o.append((i,s,t-a,b-a));break
    return o
if __name__=='__main__':
    import time
    mode=sys.argv[1];names=sys.argv[2].split(',') if len(sys.argv)>2 and sys.argv[2]!='all' else [s[0] for s in SHOTS]
    out=W+('/test' if mode=='test' else '/fr');os.makedirs(out,exist_ok=True);F=frames()
    for nme in names:
        reset();t0=time.time();go=BUILD[nme]();print(nme,'build',round(time.time()-t0,1),len(S.collection.objects),flush=True)
        L=[f for f in F if f[1]==nme]
        if mode=='test':
            setup(360,640,16);fr=[float(x) for x in sys.argv[3].split(',')] if len(sys.argv)>3 else[.6];L=[L[min(len(L)-1,int(len(L)*q))] for q in fr]
        else:setup(576,1024,4);S.cycles.denoising_quality='FAST';S.cycles.denoising_prefilter='FAST';S.cycles.max_bounces=3;S.render.threads_mode='FIXED';S.render.threads=4
        for i,_,t,D in L:
            p=f'{out}/{nme}_{i:04d}.png' if mode=='test' else f'{out}/{i:04d}.png'
            if mode!='test' and os.path.exists(p):continue
            go(t,D);S.render.filepath=p;t0=time.time();bpy.ops.render.render(write_still=True);print(nme,i,round(time.time()-t0,1),flush=True)
