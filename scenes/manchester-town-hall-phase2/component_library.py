"""Waterhouse-inspired reusable components; metres, Blender Z up.

The library is authored in local coordinates. Symmetrical masters are cut at
X=0 and retain a live Mirror modifier. Scene copies share their mesh datablock.
No original Crazy88 mesh or generator is edited.
"""
import math
import bpy
import bmesh
from mathutils import Vector

TAU=2*math.pi


class Geometry:
    def __init__(self):self.v=[];self.f=[];self.m=[]
    def face(self,points,mat='stone'):
        n=len(self.v);self.v.extend([tuple(p) for p in points]);self.f.append(list(range(n,n+len(points))));self.m.append(mat)
    def prism(self,poly,bottom,top,mat='stone'):
        """XY polygon extruded in Z."""
        n=len(poly);start=len(self.v)
        self.v += [(x,y,bottom) for x,y in poly]+[(x,y,top) for x,y in poly]
        self.f += [[start+i for i in reversed(range(n))],[start+n+i for i in range(n)]]
        self.m += [mat,mat]
        for i in range(n):self.f.append([start+i,start+(i+1)%n,start+(i+1)%n+n,start+i+n]);self.m.append(mat)
    def relief(self,poly,y0,y1,mat='stone'):
        """XZ polygon extruded in Y."""
        start=len(self.v);n=len(poly)
        self.v += [(x,y0,z) for x,z in poly]+[(x,y1,z) for x,z in poly]
        self.f += [[start+i for i in reversed(range(n))],[start+n+i for i in range(n)]];self.m += [mat,mat]
        for i in range(n):self.f.append([start+i,start+(i+1)%n,start+(i+1)%n+n,start+i+n]);self.m.append(mat)
    def box(self,p,d,mat='stone'):
        x,y,z=p;w,l,h=d
        self.prism([(x-w/2,y-l/2),(x+w/2,y-l/2),(x+w/2,y+l/2),(x-w/2,y+l/2)],z-h/2,z+h/2,mat)
    def tube(self,points,r,mat='stone',sides=6,cap=True):
        points=[Vector(p) for p in points]
        start=len(self.v)
        for i,p in enumerate(points):
            tangent=(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
            ref=Vector((0,1,0)) if abs(tangent.y)<.9 else Vector((1,0,0))
            u=tangent.cross(ref).normalized();v=tangent.cross(u).normalized()
            self.v += [tuple(p+r*(math.cos(TAU*j/sides)*u+math.sin(TAU*j/sides)*v)) for j in range(sides)]
        for i in range(len(points)-1):
            for j in range(sides):
                self.f.append([start+i*sides+j,start+i*sides+(j+1)%sides,start+(i+1)*sides+(j+1)%sides,start+(i+1)*sides+j]);self.m.append(mat)
        if cap:
            self.f += [[start+j for j in reversed(range(sides))],[start+(len(points)-1)*sides+j for j in range(sides)]];self.m += [mat,mat]
    def cylinder(self,x,y,z0,z1,r,mat='stone',sides=12):
        self.prism([(x+r*math.cos(TAU*i/sides),y+r*math.sin(TAU*i/sides)) for i in range(sides)],z0,z1,mat)
    def ring(self,x,y,z,r,t,mat='stone',segments=20):
        self.tube([(x+r*math.cos(TAU*i/segments),y,z+r*math.sin(TAU*i/segments)) for i in range(segments+1)],t,mat)
    def sector(self,ri,ro,a0,a1,z0,z1,mat='stone',segments=8):
        for i in range(segments):
            a=a0+(a1-a0)*i/segments;b=a0+(a1-a0)*(i+1)/segments
            self.prism([(ri*math.cos(a),ri*math.sin(a)),(ro*math.cos(a),ro*math.sin(a)),
                        (ro*math.cos(b),ro*math.sin(b)),(ri*math.cos(b),ri*math.sin(b))],z0,z1,mat)


def pointed(r,spring,rise,steps=12):
    right=[(-r+2*r*math.cos(math.pi/3*i/steps),spring+rise*math.sin(math.pi/3*i/steps)/math.sin(math.pi/3)) for i in range(steps+1)]
    return [(-x,z) for x,z in right]+right[-2::-1]


def arch(g,r,spring,rise,y,t=.09,mat='light',offset=0):
    curve=pointed(r,spring,rise)
    g.tube([(x,y,z+offset) for x,z in curve],t,mat,8 if t>=.09 else 6)
    for sign in (-1,1):g.tube([(sign*r,y,.15),(sign*r,y,spring)],t,mat,6)


def column(g,x,y,height,scale=1):
    r=.16*scale
    for z,h,rad in [(0,.12,.34),(.12,.16,.29),(.28,.12,.25),(height-.48,.15,.25),(height-.33,.14,.32),(height-.19,.19,.36)]:
        g.cylinder(x,y,z,z+h,rad*scale,'light',8)
    g.cylinder(x,y,.4,height-.48,r,'granite',12)
    for i in range(4):
        a=TAU*i/4
        xx,yy=x+.22*scale*math.cos(a),y+.22*scale*math.sin(a)
        g.cylinder(xx,yy,.4,height-.48,.075*scale,'stone',8)
    for i in range(8):
        a=TAU*i/8
        # Curved foliage ribs across a flared capital, authored once.
        pts=[]
        for j in range(7):
            t=j/6;rr=(.15+.15*math.sin(t*math.pi/2))*scale
            pts.append((x+rr*math.cos(a),y+rr*math.sin(a),height-.52+.31*t))
        g.tube(pts,.028*scale,'light',6)
        tangent=(-math.sin(a),math.cos(a))
        # Broad carved leaf silhouette beside the curved central vein.
        leaf=[]
        for width,rr,zz in [(0,.18,height-.49),(-.065,.28,height-.33),(0,.37,height-.16),(.065,.28,height-.33)]:
            leaf.append((x+scale*(rr*math.cos(a)+width*tangent[0]),y+scale*(rr*math.sin(a)+width*tangent[1]),zz))
        g.face(leaf,'light')


def window_bay(w=3.6,h=5,sill=1.1):
    g=Geometry();r=w*.265;top=h-.65;rise=min(1.65,h*.24);spring=top-rise
    curve=pointed(r,spring,rise)
    # Solid wall around a genuinely pointed aperture, not an applied arch decal.
    for s in (-1,1):g.box((s*(w/2+r)/2,0,h/2),(w/2-r,.6,h),'stone')
    g.box((0,0,sill/2),(2*r,.6,sill),'stone')
    g.relief(curve+[(r,h),(-r,h)],-.30,.30,'stone')
    g.relief([(-r,sill)]+curve+[(r,sill)],-.025,.025,'glass')
    for rr,depth,t in [(r+.04,-.34,.075),(r+.17,-.38,.055),(r+.29,-.33,.045)]:
        arch(g,rr,spring,rise,depth,t)
    for s in (-1,1):
        # Clustered façade shafts with layered capitals and bases.
        column(g,s*(w/2-.18),-.32,h-.12,.68)
    g.box((0,-.37,sill-.05),(2*r+.4,.38,.14),'light')
    g.box((0,-.25,h-.16),(w,.48,.18),'light')
    g.box((0,-.34,.2),(w,.24,.16),'rust')
    # Twin lancets and a quatrefoil; all halves come from one live mirrored master.
    lr=r*.42;ls=spring-.32;lrise=rise*.67
    for s in (-1,1):
        off=s*r*.48
        c=pointed(lr,ls,lrise)
        g.tube([(x+off,-.12,z) for x,z in c],.04,'light')
        for sign in (-1,1):g.tube([(off+sign*lr,-.12,sill),(off+sign*lr,-.12,ls)],.04,'light')
    g.cylinder(0,-.12,sill,ls+.12,.055,'light',10)
    rose=min(.28,r*.29);rz=top-rise*.30
    g.ring(0,-.15,rz,rose,.045,'light',20)
    for i in range(4):
        a=TAU*i/4
        g.ring(rose*.48*math.cos(a),-.17,rz+rose*.48*math.sin(a),rose*.48,.022,'light',12)
    # Fine diamond leading is baked into the shared glazing tile. Major tracery
    # and mullions remain real geometry; this removes thousands of tiny tubes.
    for z in [j*.48 for j in range(1,int(h/.48))]:
        for s in (-1,1):g.box((s*(r+w/2)/2,-.305,z),(w/2-r,.012,.014),'joint')
    return g


def arcade(width=4.8,length=5,height=4.55):
    g=Geometry();r=width/2;spring=height*.59;rise=height-spring
    curve=pointed(r,spring,rise,16)
    # Joined pointed barrel shell, with repeated transverse and diagonal ribs.
    for (x,z),(xx,zz) in zip(curve,curve[1:]):
        g.face([(x,0,z),(xx,0,zz),(xx,length,zz),(x,length,z)],'plaster')
        g.face([(x,length,z+.10),(xx,length,zz+.10),(xx,0,zz+.10),(x,0,z+.10)],'plaster')
    for y in (0,length):
        arch(g,r,spring,rise,y,.095)
    for sign in (-1,1):
        # Each repeated bay owns its leading pair. The next bay supplies the
        # trailing pair, avoiding coincident columns at array boundaries.
        column(g,sign*r,0,spring,.8)
    for sign in (-1,1):
        pts=[]
        for i in range(17):
            t=i/16;xx=sign*r*(2*t-1)
            zz=spring+rise*(math.sin(math.pi*t)**.72)
            pts.append((xx,length*t,zz-.035))
        g.tube(pts,.065,'light',8)
    g.tube([(0,0,height-.04),(0,length,height-.04)],.065,'light',8)
    for y in (0,length/2,length):g.cylinder(0,y,height-.13,height+.02,.14,'brass',12)
    return g


def floor_panel(w=4.8,l=5):
    g=Geometry();tile=.4
    for i in range(math.ceil(w/tile)):
        for j in range(math.ceil(l/tile)):
            x=-w/2+(i+.5)*tile;y=(j+.5)*tile
            a=(tile-.012)/2
            g.face([(x-a,y-a,.008),(x+a,y-a,.008),(x+a,y+a,.008),(x-a,y+a,.008)],'floorlight' if (i+j)%2==0 else 'floorred')
    for x in (-w/2,w/2):g.box((x,l/2,.012),(.09,l,.018),'granite')
    return g


def pinnacle(height=3.4):
    g=Geometry()
    for z,h,w in [(0,.25,.72),(.25,.18,.6),(.43,1.1,.4),(1.53,.18,.58)]:g.box((0,0,z+h/2),(w,w,h))
    z0=1.71
    g.v += [(-.35,-.35,z0),(.35,-.35,z0),(.35,.35,z0),(-.35,.35,z0),(0,0,height)]
    n=len(g.v)-5
    for face in [(0,3,2,1),(0,1,4),(1,2,4),(2,3,4),(3,0,4)]:g.f.append([n+i for i in face]);g.m.append('light')
    for z in (2,2.4,2.8):
        for s in (-1,1):g.tube([(s*.16,0,z),(s*.29,0,z+.08),(s*.19,0,z+.2)],.05,'light',6)
    return g


def dormer(w=2.6):
    g=Geometry();r=w*.29;spring=.85;rise=.95
    # Wall panel and pointed opening follow the same bay generator language.
    g.box((0,0,.2),(w,.3,.4))
    for s in (-1,1):g.box((s*(r+w/2)/2,0,.95),(w/2-r,.3,1.5))
    c=pointed(r,spring,rise)
    g.relief(c+[(w/2,1.6),(0,2.9),(-w/2,1.6)],-.15,.15)
    g.relief([(-r,.4)]+c+[(r,.4)],0,.03,'glass')
    arch(g,r,spring,rise,-.21,.07)
    for s in (-1,1):
        g.tube([(s*w/2,-.23,1.6),(0,-.23,2.9)],.09,'light')
        g.face([(s*w/2,-.1,1.6),(0,-.1,2.9),(0,2,2.9),(s*w/2,2,1.6)],'slate')
        g.face([(s*w/2,0,0),(s*w/2,2,0),(s*w/2,2,1.6),(s*w/2,0,1.6)],'stone')
    g.cylinder(0,-.1,2.9,3.25,.07,'light',8)
    return g


def chimney():
    g=Geometry();g.box((0,0,1.35),(1.05,.7,2.7),'stone')
    for z in (.15,2.3,2.65):g.box((0,0,z),(1.3,.94,.17),'light')
    for x in (-.32,0,.32):g.cylinder(x,0,2.7,3.3,.12,'rust',10)
    return g


def balustrade_panel(width=.62):
    g=Geometry()
    for x in (-width/2,width/2):g.cylinder(x,0,0,.92,.05,'light',6)
    g.box((0,0,.08),(width+.08,.16,.12),'light')
    c=pointed(width*.33,.45,.28,8)
    g.tube([(x,-.005,z) for x,z in c],.038,'light',4)
    for s in (-1,1):g.tube([(s*width*.33,0,.12),(s*width*.33,0,.45)],.038,'light',4)
    g.tube([(.14*math.cos(TAU*i/12),-.01,.48+.14*math.sin(TAU*i/12)) for i in range(13)],.025,'light',4)
    return g


def hall_truss(width=15.3):
    g=Geometry();r=width/2
    for d in (0,.12,-.12):arch(g,r,8.5,10.1,d,.12,'oak')
    for s in (-1,1):
        g.box((s*r,0,7.3),(.4,.65,1.1),'light')
        g.tube([(s*r,0,8.3),(s*(r-1.6),0,9.6),(s*(r-3.0),0,12.1)],.15,'oak')
        g.box((s*(r-1.0),0,9.3),(2.0,.38,.28),'oak')
        for off in (1.1,2.5,4.1):
            x=s*(r-off)
            theta=math.acos((abs(x)+r)/(2*r))
            arch_height=8.5+10.1*math.sin(theta)/math.sin(math.pi/3)
            ceiling_height=15.5+4.2*off/r
            g.tube([(x,0,arch_height),(x,0,ceiling_height)],.065,'oak',8)
    return g


def lantern():
    g=Geometry();g.cylinder(0,0,0,.7,.025,'iron',8)
    for z in (.7,1.4):g.prism([(.3*math.cos(TAU*i/6),.3*math.sin(TAU*i/6)) for i in range(6)],z,z+.07,'iron')
    for i in range(6):
        a=TAU*i/6;g.cylinder(.27*math.cos(a),.27*math.sin(a),.75,1.45,.025,'iron',6)
    g.cylinder(0,0,.78,1.35,.16,'glow',8)
    return g


def make_master(name,g,materials,collection,mirror=False):
    mesh=bpy.data.meshes.new(name+' / shared definition')
    mesh.from_pydata(g.v,[],g.f);mesh.update()
    slots=list(materials)
    for m in materials.values():mesh.materials.append(m)
    for p,key in zip(mesh.polygons,g.m):p.material_index=slots.index(key)
    bm=bmesh.new();bm.from_mesh(mesh)
    if mirror:
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
            dist=.000001,plane_co=(0,0,0),plane_no=(1,0,0),clear_inner=True,clear_outer=False)
        centre_faces=[f for f in bm.faces if all(abs(v.co.x)<1e-6 for v in f.verts)]
        if centre_faces:bmesh.ops.delete(bm,geom=centre_faces,context='FACES_ONLY')
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(mesh);bm.free();mesh.update()
    uv=mesh.uv_layers.new(name='Metric 2m component UV').data
    for face in mesh.polygons:
        axis=max(range(3),key=lambda i:abs(face.normal[i]));axes=[i for i in range(3) if i!=axis]
        for li in face.loop_indices:
            v=mesh.vertices[mesh.loops[li].vertex_index].co
            uv[li].uv=(v[axes[0]]/2,v[axes[1]]/2)
    obj=bpy.data.objects.new(name,mesh);collection.objects.link(obj)
    obj['architectural_component']=name
    obj['construction']='Half component + live Mirror' if mirror else 'Parameterized reusable geometry'
    if mirror:
        m=obj.modifiers.new('Component symmetry - edit one half','MIRROR')
        m.use_clip=True;m.use_mirror_merge=True;m.merge_threshold=.00001
    return obj
