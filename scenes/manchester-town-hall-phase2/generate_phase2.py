"""Phase 2 native Blender master and standalone DarkRide Version 139 exporter.

Run in Blender 4.5, background, factory-startup. Output ONLY to this directory.
Optional -- --no-render or --preview NAME (frontage,entrance,staircase,hall,aerial,exterior).
All world dimensions are metres. DarkRide (x,y,z) -> Blender (x,-z,y).
"""
import sys
sys.dont_write_bytecode=True
import argparse
import collections
import copy
import hashlib
import json
import math
from pathlib import Path
import runpy
import uuid
import bpy
import bmesh
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PHASE1=ROOT/'scenes/manchester-town-hall'
sys.path.insert(0,str(HERE))
from component_library import Geometry,make_master,window_bay,arcade,floor_panel,pinnacle,dormer,chimney,balustrade_panel,hall_truss,lantern,arch,column,pointed,TAU
old=runpy.run_path(str(PHASE1/'generate.py'),run_name='phase1_readonly_utilities')
trapezoids=old['trapezoids'];inside=old['inside'];area=old['area']
layout1=json.loads((PHASE1/'layout.json').read_text())
geometry1=json.loads((PHASE1/'geometry.json').read_text())
world1=json.loads((PHASE1/'manchester-town-hall-v139.json').read_text())
reference=json.loads((ROOT/'crazy88-test-domain-corrected-v139.json').read_text())
assert reference['Version']==139 and len([e for e in reference['Entities'] if e['type']=='Model'])==89
NS=uuid.UUID('51d9c5e5-1cd8-4b47-a459-c2bfab51b75c')
LEVELS=[0.,5.,12.,19.]
R_IN,R_OUT,R_HOLE=1.95,3.95,4.18
parser=argparse.ArgumentParser()
parser.add_argument('--no-render',action='store_true')
parser.add_argument('--preview',default='all')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
for name in ('models','textures','previews'):(HERE/name).mkdir(exist_ok=True)


def dump(name,value):(HERE/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def B(p):return Vector((p[0],-p[2],p[1]))
def D(p):return [p[0],p[2],-p[1]]
def vec(p):return dict(zip('xyz',p))
def yaw(a):return dict(x=0,y=math.sin(a/2),z=0,w=math.cos(a/2))
def col(name,parent=None):
    c=bpy.data.collections.new(name);(parent.children if parent else bpy.context.scene.collection.children).link(c);return c


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene;scene.name='Manchester Town Hall - Phase 2 Gothic master'
scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
scene['coordinates']='DarkRide X,Y,Z -> Blender X,-Z,Y; metres. Four walking floors 0,5,12,19.'
scene['design']='Reusable mirrored Gothic components; linked mesh instances; separate export chunks.'
floors={i:col(f'{i:02d} Floor {i} - {LEVELS[i]:g} m') for i in range(4)}
facades=col('10 Facades - linked Gothic bays')
facade_floors={i:col(f'Facade storey {i}',facades) for i in range(4)}
arcades=col('11 Ceremonial arcades - repeated vaulted bays')
arcade_floors={i:col(f'Arcades floor {i}',arcades) for i in range(4)}
stairs_col=col('12 Grand curved stairs')
stair_cols={i:col(s['name'],stairs_col) for i,s in enumerate(layout1['shafts'])}
hall_col=col('13 Great Hall - timber and stone')
roof_col=col('14 Roof - planar hips valleys and gables')
tower_col=col('15 Clock tower - 85 m')
courts_col=col('16 Three courtyards')
details_col=col('17 Reused Crazy88 and interior details')
lights_col=col('18 Lighting and cameras')
library_col=col('90 MASTER COMPONENT LIBRARY - edit here')
library_col.hide_render=True;library_col.hide_viewport=True

# Tileable image textures are packed into Blender and FBX. No external downloads.
palette={
    'stone':((.52,.40,.27),.88),'light':((.78,.68,.50),.78),
    'rust':((.40,.23,.13),.86),'joint':((.25,.20,.15),.95),
    'granite':((.22,.16,.13),.3),'oak':((.18,.066,.024),.45),
    'slate':((.105,.15,.17),.7),'plaster':((.86,.79,.64),.9),
    'glass':((.22,.36,.33),.24),'lead':((.09,.105,.10),.48),
    'brass':((.50,.31,.085),.32),'iron':((.045,.037,.031),.6),
    'glow':((1.,.50,.13),.3),'floorlight':((.75,.64,.46),.4),
    'floorred':((.29,.09,.047),.4),'paving':((.34,.34,.30),.9),'leadroof':((.27,.30,.31),.8)}
materials={}
for key,(color,roughness) in palette.items():
    m=bpy.data.materials.new('MTH / '+key);m.diffuse_color=(*color,1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=roughness
    if key in ('brass','iron','lead'):bs.inputs['Metallic'].default_value=.72
    if key=='glow':bs.inputs['Emission Color'].default_value=(*color,1);bs.inputs['Emission Strength'].default_value=4
    if key in ('stone','light','rust','oak','slate','plaster','granite','glass'):
        n=256;yy,xx=np.mgrid[0:n,0:n];u=xx/n;v=yy/n
        grain=.02*np.sin(TAU*u*7)*np.sin(TAU*v*11)+.01*np.sin(TAU*(u*31+v*23))
        if key=='oak':grain=.16*np.sin(TAU*(u*24+.6*np.sin(TAU*v*2)))+.06*np.sin(TAU*u*57)
        if key=='slate':grain += -.14*((yy%64)<3)-.10*((xx+(yy//64%2)*32)%64<2)
        if key in ('stone','light','rust'):grain += -.04*((yy%64)<2)
        if key=='glass':
            # Tileable diamond leading, with restrained amber/green pane variation.
            diagonal1=np.mod(u*8+v*4,1);diagonal2=np.mod(u*8-v*4,1)
            lead=(diagonal1<.045)|(diagonal2<.045)
            grain=.12*np.sin(TAU*(u*4+v*2));grain[lead]=-.80
        a=np.ones((n,n,4),dtype=np.float32)
        for i,c in enumerate(color):a[:,:,i]=np.clip(c*(1+grain),0,1)
        im=bpy.data.images.new('MTH tile / '+key,width=n,height=n)
        im.pixels.foreach_set(a.ravel());im.filepath_raw=str(HERE/'textures'/(key+'.png'));im.file_format='PNG';im.save();im.pack()
        tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=im;tex.extension='REPEAT'
        m.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
    materials[key]=m

instances=[];chunk_objects=collections.defaultdict(list);native=[];stair_data=[];component_usage=collections.Counter();library={};roof_patches=[];omitted_arcades=[]


def entity(name,kind,p,d,**kw):
    e=dict(id=str(uuid.uuid5(NS,name)),name='MTH Gothic / '+name,type=kind,position=vec(p),dimensions=vec(d),
        registrationPoint=vec([.5,.5,.5]),rotation=yaw(0),dynamic=False,collisionless=True,visible=True,lifetime=-1)
    e.update(kw);native.append(e);return e


def collision(name,p,d,angle=0):
    return entity(name,'Box',p,d,rotation=yaw(angle),collisionless=False,visible=False,shape='Cube')


def add_native_old(c):
    return collision(c['name'],c['p'],c['d'],math.radians(c['angle']))


def raw_object(name,g,collection,chunk):
    obj=make_master(name,g,materials,collection,False)
    obj['export_chunk']=chunk;chunk_objects[chunk].append(obj);return obj


def component(name,g,mirror=True):
    obj=make_master(name,g,materials,library_col,mirror)
    library[name]=obj;return obj


def place(name,master,p,collection,chunk,rotation=0,scale=(1,1,1)):
    if master.name=='Gothic vaulted arcade':
        for sign in (-1,1):
            bp=B(p)+Matrix.Rotation(rotation,3,'Z') @ Vector((sign*2.4*scale[0],0,0));dp=D(bp)
            if any(abs(LEVELS[r['level']]-p[1])<.01 and math.dist([dp[0],dp[2]],r['door'])<.85 for r in layout1['rooms']):
                omitted_arcades.append(dict(name=name,reason='Leading clustered pier would obstruct an existing room door.'))
                return None
    obj=master.copy();obj.data=master.data;obj.name=name;collection.objects.link(obj)
    obj.location=B(p);obj.rotation_euler.z=rotation;obj.scale=scale
    obj['export_chunk']=chunk;chunk_objects[chunk].append(obj);instances.append(obj)
    component_usage[master.name]+=1
    if master.name=='Gothic vaulted arcade':
        for sign in (-1,1):
            bp=B(p)+Matrix.Rotation(rotation,3,'Z') @ Vector((sign*2.4*scale[0],0,0))
            dp=D(bp)
            collision(name+f' clustered pier {sign}',[dp[0],p[1]+1.2*scale[2],dp[2]],[.42*scale[0],2.4*scale[2],.42],rotation)
    return obj


def prism_world(g,poly,y0,y1,mat):
    g.prism([(x,-z) for x,z in poly],y0,y1,mat)


def box_world(g,p,d,angle=0,mat='stone'):
    x,y,z=p;w,h,l=d;a=math.radians(angle)
    pts=[(x+dx*math.cos(a)+dz*math.sin(a),z-dx*math.sin(a)+dz*math.cos(a)) for dx,dz in [(-w/2,-l/2),(w/2,-l/2),(w/2,l/2),(-w/2,l/2)]]
    prism_world(g,pts,y-h/2,y+h/2,mat)


def floor_slab(name,outer,holes,y,collection,mat='floorlight'):
    g=Geometry()
    for ti,poly in enumerate(trapezoids(outer,holes)):
        prism_world(g,poly,y-.3,y,mat)
        z0,z1=poly[0][1],poly[2][1];n=max(1,math.ceil((z1-z0)/.5))
        for j in range(n):
            t0,t1=j/n,(j+1)/n
            left=max(poly[0][0]+(poly[3][0]-poly[0][0])*t for t in (t0,t1))
            right=min(poly[1][0]+(poly[2][0]-poly[1][0])*t for t in (t0,t1))
            if right-left<.005:continue
            lo,hi=z0+(z1-z0)*t0,z0+(z1-z0)*t1
            collision(name+f' slab {ti}-{j}',[(left+right)/2,y-.15,(lo+hi)/2],[right-left,.3,hi-lo])
    return raw_object(name,g,collection,name)


# The small library drives both geometry and export. Every bay keeps live symmetry.
for h in (3,5,7):component(f'Traceried facade bay H{h}',window_bay(3.6,h,min(1.1,h*.28)))
component('Great Hall tall traceried bay',window_bay(5.05,15.8,4.0))
component('Gothic vaulted arcade',arcade())
component('Encaustic floor bay',floor_panel(),False)
component('Crocketed pinnacle',pinnacle())
component('Gabled dormer',dormer())
component('Triple flue chimney',chimney())
component('Pierced stone balustrade panel',balustrade_panel())
component('Hammerbeam Gothic hall truss',hall_truss())
component('Bronze lantern',lantern())
quarter=Geometry();radius=5.12
for ang in (math.pi/4,3*math.pi/4):column(quarter,radius*math.cos(ang),radius*math.sin(ang),2.95,.85)
for rib_offset in (-.07,.07):
    points=[]
    for i in range(25):
        t=i/24;a=math.pi/4+t*math.pi/2
        points.append(((radius+rib_offset)*math.cos(a),(radius+rib_offset)*math.sin(a),2.95+1.55*math.sin(math.pi*t)**.72))
    quarter.tube(points,.09,'light',8)
component('Curved stairwell Gothic arcade',quarter)
door=Geometry()
for rr,dep,t in [(.71,-.05,.07),(.83,-.10,.05),(.94,-.06,.045)]:arch(door,rr,1.8,.65,dep,t)
door.relief(pointed(.71,1.8,.65)+[(.71,2.7),(-.71,2.7)],-.06,.10,'light')
component('Carved interior door surround',door)

# Floors preserve Phase 1 coordinates and courts; only the stair openings change.
outer=layout1['floors'][0]['outer'];courts=[c['polygon'] for c in layout1['courtyards']]
hall=layout1['hall']['polygon'];hall_x=(hall[0][0]+hall[1][0])/2
hx0,hx1=hall[0][0],hall[1][0];hz0,hz1=hall[0][1],hall[2][1]
shafts=[];floor_specs=[]
for s in layout1['shafts']:
    x,z=s['center'];ring=[[x+R_HOLE*math.cos(TAU*i/64),z+R_HOLE*math.sin(TAU*i/64)] for i in range(64)]
    shafts.append(dict(name=s['name'],center=s['center'],opening=ring,orientation=s['orientation'],landing_point=s['landing_point']))
for level,y in enumerate(LEVELS):
    holes=courts+([s['opening'] for s in shafts] if level else [])+([hall] if level==3 else [])
    floor_slab(f'floor-{level}',outer,holes,y,floors[level])
    floor_specs.append(dict(level=level,elevation=y,outer=outer,holes=holes))

# Rebuild original interior partitions from their actual collision definitions.
# This separates façade/courtyard/room geometry without changing room doors.
wall_geometry={i:Geometry() for i in range(4)};court_geometry={i:Geometry() for i in range(4)}
for c in layout1['collision_boxes']:
    group=c['group'];name=c['name']
    if group.startswith('stairs') or group.startswith('floor-') or group.startswith('tower-upper') or group=='hall-walls':continue
    if group.startswith('walls-'):
        level=int(group[-1])
        if 'exterior' in name:continue
        target=court_geometry[level] if ' court ' in name else wall_geometry[level]
        box_world(target,c['p'],c['d'],c['angle'],'stone' if ' court ' in name else 'plaster')
        add_native_old(c)
    elif group.startswith('court-paving') or group in ('entrance-apron','tower-floor','attic-ceiling'):
        add_native_old(c)
    elif group=='tower-lower':add_native_old(c)
for level in range(4):
    raw_object(f'Interior partitions {level}',wall_geometry[level],floors[level],f'interior-{level}')
    raw_object(f'Courtyard walls {level}',court_geometry[level],courts_col,f'court-walls-{level}')
for name in ('court-paving-princess','court-paving-lloyd','court-paving-cooper','entrance-apron','tower-floor','attic-ceiling'):
    record=geometry1['meshes'][name];g=Geometry();center=record['center']
    g.v=[tuple(B([v[i]+center[i] for i in range(3)])) for v in record['vertices']]
    g.f=record['faces'];g.m=['paving' if 'paving' in name or 'apron' in name else 'plaster']*len(g.f)
    raw_object(name,g,courts_col if 'court' in name else (roof_col if 'ceiling' in name else floors[0]),name)

# Facades share only three bay definitions. Front bay centres are explicitly mirrored.
facade_positions=[]
for edge,(a,b) in enumerate(zip(outer,outer[1:]+outer[:1])):
    dx,dz=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dz);t=(dx/L,dz/L)
    # Local +Y faces inward, local -Y outward; polygon orientation sets sign.
    rotation=math.atan2(-dz,dx)
    front=edge==5
    if front:
        coords=[(s*(7.2+3.6*k),0) for s in (-1,1) for k in range(10)]
        # Exact projection onto the traced sloping frontage.
        positions=[([x,a[1]+(x-a[0])/dx*dz],3.6) for x,_ in coords if min(a[0],b[0])+1.8<x<max(a[0],b[0])-1.8]
    else:
        count=max(1,round(L/3.6));positions=[([a[0]+dx*(i+.5)/count,a[1]+dz*(i+.5)/count],L/count) for i in range(count)]
    for level,y in enumerate(LEVELS):
        h=5 if level==0 else (3 if level==3 else 7)
        for i,(p,width) in enumerate(positions):
            place(f'E{edge} / storey {level} / bay {i:02d}',library[f'Traceried facade bay H{h}'],[p[0],y,p[1]],
                facade_floors[level],f'facade-{edge}-{level}',rotation,(width/3.6,1,1))
            facade_positions.append(dict(edge=edge,level=level,center=p,width=width))
        if front:
            # Bespoke closures at the irregular end junctions and tower abutments.
            # Repeated bays stay untouched; no invisible vertical façade gaps.
            spans=sorted([(p[0]-w/2,p[0]+w/2) for p,w in positions]+[(-4.75,4.75)])
            cursor=min(a[0],b[0]);g=Geometry()
            for left,right in spans+[(max(a[0],b[0]),max(a[0],b[0]))]:
                if left>cursor+.001:
                    mid=(left+cursor)/2;zz=a[1]+(mid-a[0])/dx*dz
                    box_world(g,[mid,y+h/2,zz],[left-cursor,h,.6],math.degrees(rotation),'stone')
                cursor=max(cursor,right)
            raw_object(f'Front bespoke corner and tower closures {level}',g,facade_floors[level],f'facade-junctions-{level}')
        # Sensible static wall/glass collision, with the entrance portal kept clear.
        if front:
            for sign in (-1,1):
                xa,xb=(min(a[0],b[0]),-1.8) if sign<0 else (1.8,max(a[0],b[0]))
                mid=(xa+xb)/2;zz=a[1]+(mid-a[0])/dx*dz
                collision(f'Front facade collision L{level} {sign}',[mid,y+h/2,zz],[xb-xa,h,.60],rotation)
            collision(f'Front portal lintel L{level}',[0,y+(3.5+h)/2,a[1]-a[0]/dx*dz],[3.6,max(.1,h-3.5),.6],rotation) if h>3.5 else None
        else:collision(f'Facade collision {edge} L{level}',[(a[0]+b[0])/2,y+h/2,(a[1]+b[1])/2],[L,h,.6],rotation)
    # Layered string courses unify the composed façade and articulate floor levels.
    trim=Geometry()
    for yy in (.2,4.85,11.85,18.85,22):
        box_world(trim,[(a[0]+b[0])/2,yy,(a[1]+b[1])/2],[L,.18,.82],math.degrees(rotation),'light')
    box_world(trim,[(a[0]+b[0])/2,22.12,(a[1]+b[1])/2],[L,.35,.42],math.degrees(rotation),'stone')
    box_world(trim,[(a[0]+b[0])/2,22.32,(a[1]+b[1])/2],[L,.12,.66],math.degrees(rotation),'light')
    raw_object(f'Continuous carved string courses {edge}',trim,facades,f'facade-trim-{edge}')

# Carved door surrounds repeat around ordinary rooms without obstructing apertures.
for room in layout1['rooms']:
    if room['name']=='Great Hall':continue
    p=room['door'];poly=room['polygon'];nearest=None
    for a,b in zip(poly,poly[1:]+poly[:1]):
        midpoint=[(a[i]+b[i])/2 for i in range(2)]
        dist=math.hypot(midpoint[0]-p[0],midpoint[1]-p[1])
        if nearest is None or dist<nearest[0]:nearest=(dist,math.atan2(-(b[1]-a[1]),b[0]-a[0]))
    place(room['name']+' / carved doorway',library['Carved interior door surround'],[p[0],LEVELS[room['level']],p[1]],
        details_col,f'doors-{room["level"]}',nearest[1])

# Ceremonial entrance and cross-hall. Arcades are linked copies, matching Aurora's
# curved shell/rib technique in Gothic stone rather than science-fiction materials.
arcade_placements=[]
for level in range(3):
    base=LEVELS[level];zscale=1 if level==0 else 1.4
    zc=-33.93374295687471
    for k in range(15):
        x=-37.5+k*5
        if any(abs(x+2.5-s['center'][0])<6 for s in shafts[:2]):continue
        # Local Y follows global +X; local X crosses the corridor.
        place(f'Cross hall L{level} vaulted bay {k}',library['Gothic vaulted arcade'],[x,base,zc],arcade_floors[level],f'arcade-{level}',-math.pi/2,(1,1,zscale))
        place(f'Cross hall L{level} mosaic {k}',library['Encaustic floor bay'],[x,base,zc],arcade_floors[level],f'floor-pattern-{level}',-math.pi/2)
        arcade_placements.append(dict(level=level,kind='cross-hall',start=[x,zc],end=[x+5,zc]))
    for k in range(3):
        zz=-49.5+k*4.2
        place(f'Entrance vaulted bay {level}-{k}',library['Gothic vaulted arcade'],[0,base,zz],arcade_floors[level],f'arcade-{level}',math.pi,(1,.84,zscale))
        place(f'Entrance mosaic {level}-{k}',library['Encaustic floor bay'],[0,base,zz],arcade_floors[level],f'floor-pattern-{level}',math.pi,(1,.84,1))
    # Repeated ribs along the side corridors, with clear passage centres.
    for route in [r for r in layout1['routes'] if r['level']==level and r['name'].endswith('corridor')]:
        A,C=route['points'];L=math.dist(A,C);dx,dz=(C[0]-A[0])/L,(C[1]-A[1])/L
        n=max(1,int(L/5));rot=math.atan2(-dx,-dz)
        for k in range(n):
            p=[A[0]+dx*k*L/n,A[1]+dz*k*L/n]
            pend=[p[0]+dx*L/n,p[1]+dz*L/n]
            if any(old['line_distance'](s['center'],p,pend)<6.4 for s in shafts):continue
            place(f'{route["name"]} / rib-vault bay {k}',library['Gothic vaulted arcade'],[p[0],base,p[1]],arcade_floors[level],f'arcade-{level}',rot,(.74,L/n/5,zscale))

# Sweeping 360-degree storey circuits: two 150-degree flights, two 30-degree
# landings. Same core centres and arrivals on every level, wider circular holes.
def radial_proxy(name,cx,cz,ri,ro,a0,a1,top,height=.24):
    angle=(a0+a1)/2;count=4
    ids=[]
    for j in range(count):
        r=ri+(ro-ri)*(j+.5)/count
        # Box local X is radial; local Z is tangent. Adjacent slices overlap 2 cm.
        ids.append(collision(name+f' radial slice {j}',[cx+r*math.cos(angle),top-height/2,cz+r*math.sin(angle)],
            [(ro-ri)/count+.025,height,r*(a1-a0)*1.08],-angle)['id'])
    return ids


for si,s in enumerate(shafts):
    cx,cz=s['center'];orient=math.radians(s['orientation'])
    for level,base in enumerate(LEVELS):
        g=Geometry();chunk=f'stair-{si}-{level}'
        if level<3:
            for quarter_index in range(4):
                angle=quarter_index*math.pi/2
                anchors=[]
                for a in (math.pi/4,3*math.pi/4):
                    bb=B([cx,base,cz])+Matrix.Rotation(angle,3,'Z') @ Vector((5.12*math.cos(a),5.12*math.sin(a),0))
                    dd=D(bb);anchors.append([dd[0],dd[2]])
                # Keep the arrival sector open and anchor only on solid interior floor.
                arrival_angle=-math.pi/2+orient
                blocked=False
                for anchor in anchors:
                    aa=math.atan2(anchor[1]-cz,anchor[0]-cx)
                    delta=abs((aa-arrival_angle+math.pi)%TAU-math.pi)
                    if delta<.58 or not inside(anchor,outer) or any(inside(anchor,c) for c in courts):blocked=True
                if blocked:continue
                place(f'{s["name"]} L{level} surrounding Gothic arcade {quarter_index}',library['Curved stairwell Gothic arcade'],[cx,base,cz],stair_cols[si],f'stair-surround-{si}-{level}',angle,(1,1,1 if level==0 else 1.4))
                for j,anchor in enumerate(anchors):
                    collision(f'{s["name"]} L{level} surrounding pier {quarter_index}-{j}',[anchor[0],base+1.4,anchor[1]],[.5,2.8,.5])
        def stair_sector(ri,ro,a0,a1,y0,y1,mat='light',segments=6):
            # D angle increases into Blender's negative Y direction.
            for j in range(segments):
                a=a0+(a1-a0)*j/segments;b=a0+(a1-a0)*(j+1)/segments
                poly=[[cx+ri*math.cos(a),cz+ri*math.sin(a)],[cx+ro*math.cos(a),cz+ro*math.sin(a)],
                      [cx+ro*math.cos(b),cz+ro*math.sin(b)],[cx+ri*math.cos(b),cz+ri*math.sin(b)]]
                prism_world(g,poly,y0,y1,mat)
        start=math.radians(-105)+orient;end=math.radians(-75)+orient
        stair_sector(R_IN,4.7,start,end,base-.25,base)
        for j in range(5):radial_proxy(f'{s["name"]} L{level} full landing {j}',cx,cz,R_IN,4.7,start+(end-start)*j/5,start+(end-start)*(j+1)/5,base)
        # Full-floor edge guard leaves a generous radial entry at the landing.
        for j in range(42):
            a=math.radians(-75+330*(j+.5)/42)+orient
            x,z=cx+4.25*math.cos(a),cz+4.25*math.sin(a)
            place(f'{s["name"]} L{level} gallery balustrade {j}',library['Pierced stone balustrade panel'],[x,base,z],stair_cols[si],chunk,math.pi/2-a)
            collision(f'{s["name"]} L{level} gallery guard {j}',[x,base+.52,z],[.63,1.04,.12],math.pi/2-a)
        g.tube([B([cx+4.25*math.cos(math.radians(-75+330*j/96)+orient),base+.96,cz+4.25*math.sin(math.radians(-75+330*j/96)+orient)]) for j in range(97)],.09,'light',8)
        if level==3:
            raw_object(f'{s["name"]} / attic landing',g,stair_cols[si],chunk);continue
        rise=LEVELS[level+1]-base;n=34 if level==0 else 40;per=n//2;riser=rise/n
        rec=dict(name=s['name']+f' {level}-{level+1}',shaft=si,from_level=level,to_level=level+1,
            center=[cx,cz],inner_radius=R_IN,outer_radius=R_OUT,riser=riser,risers=n,
            walking_radius=2.95,minimum_walking_going=2.55*math.radians(150/per),treads=[],landings=[])
        for flight in range(2):
            astart=math.radians(-75+180*flight)+orient;da=math.radians(150)/per
            ybase=base+flight*rise/2
            # A continuous helical waist closes the soffit below the stepped treads.
            for j in range(per*3):
                t0,t1=j/(per*3),(j+1)/(per*3)
                a0,a1=astart+math.radians(150)*t0,astart+math.radians(150)*t1
                bottom0,bottom1=ybase+rise/2*t0-.43,ybase+rise/2*t1-.43
                for rad in (R_IN,R_OUT):
                    g.face([B([cx+rad*math.cos(a0),bottom0,cz+rad*math.sin(a0)]),B([cx+rad*math.cos(a1),bottom1,cz+rad*math.sin(a1)]),
                            B([cx+rad*math.cos(a1),bottom1+.30,cz+rad*math.sin(a1)]),B([cx+rad*math.cos(a0),bottom0+.30,cz+rad*math.sin(a0)])],'light')
                g.face([B([cx+R_IN*math.cos(a0),bottom0,cz+R_IN*math.sin(a0)]),B([cx+R_OUT*math.cos(a0),bottom0,cz+R_OUT*math.sin(a0)]),
                        B([cx+R_OUT*math.cos(a1),bottom1,cz+R_OUT*math.sin(a1)]),B([cx+R_IN*math.cos(a1),bottom1,cz+R_IN*math.sin(a1)])],'light')
            for rad in (R_IN-.05,R_OUT+.06):
                for offset,thickness in ((1.,.09),(.09,.075)):
                    g.tube([B([cx+rad*math.cos(astart+math.radians(150)*j/(per*3)),ybase+rise/2*j/(per*3)+offset,
                               cz+rad*math.sin(astart+math.radians(150)*j/(per*3))]) for j in range(per*3+1)],thickness,'light',8)
            for j in range(per):
                a0,a1=astart+j*da,astart+(j+1)*da;top=ybase+(j+1)*riser
                stair_sector(R_IN,R_OUT,a0,a1,top-.28,top)
                ids=radial_proxy(f'{s["name"]} L{level} flight {flight} tread {j}',cx,cz,R_IN,R_OUT,a0,a1,top)
                am=(a0+a1)/2
                rec['treads'].append(dict(top=top,angle0=a0,angle1=a1,proxy_ids=ids,
                    sample=[cx+2.95*math.cos(am),top,cz+2.95*math.sin(am)]))
                for rad in (R_IN-.05,R_OUT+.06):
                    x,z=cx+rad*math.cos(am),cz+rad*math.sin(am)
                    place(f'{s["name"]} L{level} pierced flight rail {flight}-{j}-{rad}',library['Pierced stone balustrade panel'],[x,top,z],stair_cols[si],chunk,math.pi/2-am,(rad*da/.62,1,1))
                    collision(f'{s["name"]} L{level} flight guard {flight}-{j}-{rad}',[x,top+.5,z],[rad*da*1.05,1,.12],math.pi/2-am)
            if flight==0:
                a0,a1=math.radians(75)+orient,math.radians(105)+orient
                top=base+rise/2;stair_sector(R_IN,R_OUT+.12,a0,a1,top-.25,top)
                for j in range(5):radial_proxy(f'{s["name"]} L{level} half landing {j}',cx,cz,R_IN,R_OUT+.12,a0+(a1-a0)*j/5,a0+(a1-a0)*(j+1)/5,top)
                rec['landings'].append(dict(elevation=top,angle0=a0,angle1=a1))
        raw_object(f'{s["name"]} / curved flights {level}',g,stair_cols[si],chunk)
        stair_data.append(rec)

# Great Hall: tall twin-lancet walls, hammerbeams, panelling, roof and dais.
hallg=Geometry()
for side in (-1,1):
    xx=hx0 if side<0 else hx1;rot=math.pi/2 if side<0 else -math.pi/2
    for j in range(6):
        z=hz0+(j+.5)*(hz1-hz0)/6
        place(f'Great Hall / {side} traceried bay {j}',library['Great Hall tall traceried bay'],[xx,12,z],hall_col,'hall-windows',rot)
        collision(f'Great Hall glazed wall {side}-{j}',[xx,19.9,z],[.45,15.8,(hz1-hz0)/6])
        for k in range(3):
            zz=z+(k-1)*1.5
            box_world(hallg,[xx-side*.23,13.2,zz],[.16,2.4,1.35],0,'oak')
    # Clustered stone corbels support the repeated timber ribs.
    for j in range(7):
        z=hz0+j*(hz1-hz0)/6
        gg=Geometry();column(gg,0,0,8.1,1.2)
        master=library.get('Great Hall clustered pier') or component('Great Hall clustered pier',gg)
        place(f'Great Hall clustered pier {side}-{j}',master,[xx-side*.45,12,z],hall_col,'hall-piers')
        collision(f'Great Hall clustered pier collision {side}-{j}',[xx-side*.45,16,z],[.7,8,.7])
for j in range(7):
    z=hz0+j*(hz1-hz0)/6
    place(f'Great Hall hammerbeam truss {j}',library['Hammerbeam Gothic hall truss'],[hall_x,12,z],hall_col,'hall-trusses')
endg=Geometry();end_outline=[[-(hx1-hx0)/2,0],[(hx1-hx0)/2,0],[(hx1-hx0)/2,15.8],[-(hx1-hx0)/2,15.8]]
rose_poly=[[2.55*math.cos(TAU*i/64),10.7+2.55*math.sin(TAU*i/64)] for i in range(64)]
door_hole=[[-1.65,0]]+pointed(1.65,2.5,1.5)+[[1.65,0]]
for poly in trapezoids(end_outline,[door_hole,rose_poly]):endg.relief(poly,-.225,.225,'plaster')
endg.relief(rose_poly,-.025,.025,'glass')
for radius,thick in ((2.56,.12),(2.80,.09),(2.98,.06)):endg.ring(0,-.30,10.7,radius,thick,'light',48)
endg.ring(0,-.36,10.7,.55,.08,'light',24)
for i in range(8):
    a=TAU*i/8
    endg.tube([(.56*math.cos(a),-.34,10.7+.56*math.sin(a)),(2.45*math.cos(a),-.34,10.7+2.45*math.sin(a))],.065,'light',6)
    endg.ring(1.5*math.cos(a),-.34,10.7+1.5*math.sin(a),.67,.055,'light',24)
endmaster=component('Great Hall rose window and ceremonial end',endg)
for zz in (hz0,hz1):
    place(f'Great Hall complete ceremonial end {zz}',endmaster,[hall_x,12,zz],hall_col,'hall-ceremonial-ends',math.pi if zz==hz1 else 0)
    collision(f'Great Hall end lintel {zz}',[hall_x,21.9,zz],[3.4,11.8,.45])
    for side in (-1,1):collision(f'Great Hall end pier {zz} {side}',[hall_x+side*4.9,19.9,zz],[6.4,15.8,.45])
    gg=Geometry();arch(gg,1.65,2.5,1.5,-.15,.12)
    mast=library.get('Great Hall ceremonial door') or component('Great Hall ceremonial door',gg)
    place(f'Great Hall ceremonial portal {zz}',mast,[hall_x,12,zz],hall_col,'hall-portals')
box_world(hallg,[hall_x,12.1,hz1-1.5],[hx1-hx0-.8,.2,2.4],0,'oak')
collision('Great Hall dais',[hall_x,12.1,hz1-1.5],[hx1-hx0-.8,.2,2.4])
raw_object('Great Hall oak panelling and ceremonial ends',hallg,hall_col,'hall-panelling')
parquet=Geometry()
for i in range(int((hx1-hx0-.8)/.38)):
    xx=hx0+.4+(i+.5)*.38
    for j in range(13):
        z0=hz0+.3+j*2.3+(1.15 if i%2 else 0)
        z1=min(hz1-.3,z0+2.28)
        if z0>=z1:continue
        parquet.face([B([xx-.184,12.01,z0]),B([xx+.184,12.01,z0]),B([xx+.184,12.01,z1]),B([xx-.184,12.01,z1])],'oak')
raw_object('Great Hall oak parquet',parquet,hall_col,'hall-parquet')

# Clean planar hip roof: three nested, mathematically intersected eave/ridge rings.
def inset(poly,distance):
    signed=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(poly,poly[1:]+poly[:1]))
    sign=1 if signed>0 else -1;lines=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        dx,dz=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dz)
        n=[-dz/L*sign,dx/L*sign]
        lines.append(([a[0]+distance*n[0],a[1]+distance*n[1]],[dx,dz]))
    result=[]
    for i,(p,v) in enumerate(lines):
        q,w=lines[i-1];den=v[0]*w[1]-v[1]*w[0]
        t=((q[0]-p[0])*w[1]-(q[1]-p[1])*w[0])/den
        result.append([p[0]+t*v[0],p[1]+t*v[1]])
    return result


ridge=inset(outer,6.5);inner=inset(outer,13)
roofg=Geometry();roofdetail=Geometry()
for i in range(len(outer)):
    j=(i+1)%len(outer);a,b=outer[i],outer[j]
    dx,dz=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dz)
    # Height is one plane per pitch, so no sampling grid or jagged roof edges.
    side_sign=1 if inside([(a[0]+b[0])/2-dz/L*.1,(a[1]+b[1])/2+dx/L*.1],outer) else -1
    def dist(p):return ((p[0]-a[0])*(-dz/L)+(p[1]-a[1])*(dx/L))*side_sign
    for pitch,poly in [('outer',[outer[i],outer[j],ridge[j],ridge[i]]),('inner',[ridge[i],ridge[j],inner[j],inner[i]])]:
        def height(p):
            d=dist(p)
            return 22.+d if pitch=='outer' else 35.-d
        for trap in trapezoids(poly,courts+[hall]):
            roofg.face([(x,-z,height([x,z])) for x,z in trap],'slate')
            roofg.face([(x,-z,height([x,z])-.16) for x,z in reversed(trap)],'slate')
            for p,q in zip(trap,trap[1:]+trap[:1]):
                # Fill true eaves / court cuts; internal decomposition edges stay joined.
                mid=[(p[0]+q[0])/2,(p[1]+q[1])/2]
                is_cut=any(old['line_distance'](mid,c,d)<1e-6 for hole in courts+[hall] for c,d in zip(hole,hole[1:]+hole[:1]))
                if is_cut:
                    roofg.face([(p[0],-p[1],22),(q[0],-q[1],22),(q[0],-q[1],height(q)),(p[0],-p[1],height(p))],'stone')
        roof_patches.append(dict(edge=i,pitch=pitch,polygon=poly,eave=22,ridge=28.5,planar=True))
    roofdetail.tube([B([ridge[i][0],28.55,ridge[i][1]]),B([ridge[j][0],28.55,ridge[j][1]])],.09,'lead',8)
    # Repeated gabled dormers, chimneys and pinnacles rather than unique roof clutter.
    bays=max(1,int(L/10))
    for k in range(bays):
        t=(k+.5)/bays;p=[a[0]+dx*t,a[1]+dz*t]
        n=[-dz/L*side_sign,dx/L*side_sign]
        p=[p[0]+n[0]*2.0,p[1]+n[1]*2.0]
        place(f'Roof E{i} gabled dormer {k}',library['Gabled dormer'],[p[0],24,p[1]],roof_col,'roof-dormers',math.atan2(-dz,dx))
    for k in range(max(1,int(L/22))):
        t=(k+.5)/max(1,int(L/22));p=[a[0]+dx*t,a[1]+dz*t]
        n=[-dz/L*side_sign,dx/L*side_sign]
        place(f'Roof E{i} chimney stack {k}',library['Triple flue chimney'],[p[0]+n[0]*6.2,28,p[1]+n[1]*6.2],roof_col,'roof-chimneys',math.atan2(-dz,dx))
    for k in range(max(1,int(L/7))):
        t=(k+.5)/max(1,int(L/7));p=[a[0]+dx*t,a[1]+dz*t]
        place(f'Facade E{i} parapet pinnacle {k}',library['Crocketed pinnacle'],[p[0],21.9,p[1]],roof_col,'roof-pinnacles',0,(.75,.75,.75))
for trap in trapezoids(inner,courts+[hall]):
    prism_world(roofg,trap,21.84,22,'leadroof')
# Hall gable roof has a matching timber inner ceiling.
for side in (-1,1):
    xx=hx0 if side<0 else hx1
    roofg.face([(xx,-hz0,27.8),(hall_x,-hz0,32),(hall_x,-hz1,32),(xx,-hz1,27.8)],'slate')
    roofg.face([(xx,-hz1,27.5),(hall_x,-hz1,31.7),(hall_x,-hz0,31.7),(xx,-hz0,27.5)],'oak')
    for zz in (hz0,hz1):roofg.face([(xx,-zz,27.8),(hall_x,-zz,32),(hall_x,-zz,27.8)],'stone')
raw_object('Joined planar pitched roofs',roofg,roof_col,'roof-surfaces')
raw_object('Lead ridge caps',roofdetail,roof_col,'roof-ridges')

# Clock tower: hollow lower portal, articulated shaft, four clocks, belfry and spire.
tcx=-.008330505259642962;tcz=-50.22601289552502
tg=Geometry()
for with_portal in (False,True):
    sg=Geometry();outline=[[-4.75,0],[4.75,0],[4.75,40],[-4.75,40]]
    apertures=[[[-2.05,0]]+pointed(2.05,3.6,3.)+[[2.05,0]]] if with_portal else []
    for zbase,height in ((10,4.5),(17,4.5),(25,12.8)):
        for sign in (-1,1):
            off=sign*2.1;r=.68;spring=zbase+height-1.5;c=pointed(r,spring,1.5)
            hole=[(x+off,z) for x,z in [(-r,zbase)]+c+[(r,zbase)]];apertures.append(hole)
            sg.relief(hole,-.03,.03,'glass')
            for rr,dep in ((r+.03,-.33),(r+.17,-.38)):
                cc=pointed(rr,spring,1.5)
                sg.tube([(x+off,dep,z) for x,z in cc],.07,'light',6)
                for side in (-1,1):sg.tube([(off+side*rr,dep,zbase),(off+side*rr,dep,spring)],.07,'light',6)
            sg.tube([(off,-.15,zbase),(off,-.15,spring+.30)],.045,'light',6)
    for poly in trapezoids(outline,apertures):sg.relief(poly,-.25,.25,'stone')
    mast=component('Tower shaft / '+('portal and lancets' if with_portal else 'side lancets'),sg)
    for face in (-1,1):
        if with_portal:place(f'Tower portal facade {face}',mast,[tcx,0,tcz+face*4.7],tower_col,'tower-lancet-shaft',math.pi if face<0 else 0)
        else:place(f'Tower side facade {face}',mast,[tcx+face*4.7,0,tcz],tower_col,'tower-lancet-shaft',math.pi/2 if face>0 else -math.pi/2)
for yy,size in [(7.6,10.1),(20,10),(32,10.2),(39.5,10.7),(52,11.0),(62,10.6)]:
    for face in (-1,1):
        box_world(tg,[tcx,yy,tcz+face*(size/2-.2)],[size,.32,.55],0,'light')
        box_world(tg,[tcx+face*(size/2-.2),yy,tcz],[.55,.32,size],0,'light')
for yy in (40,):
    for side in (-1,1):
        box_world(tg,[tcx+side*4.5,46.2,tcz],[.6,12.4,9.5],0,'stone')
        box_world(tg,[tcx,46.2,tcz+side*4.5],[9.5,12.4,.6],0,'stone')
raw_object('Clock tower articulated lower and clock stages',tg,tower_col,'tower-stone')

clock=Geometry();clock.ring(0,-.03,0,2.65,.18,'light',64);clock.ring(0,-.16,0,2.4,.08,'brass',64)
clock.relief([(2.32*math.cos(TAU*i/64),2.32*math.sin(TAU*i/64)) for i in range(64)],0,.08,'floorlight')
for i in range(60):
    a=TAU*i/60;inner_tick=2.02 if i%5==0 else 2.15
    clock.tube([(inner_tick*math.sin(a),-.18,inner_tick*math.cos(a)),(2.25*math.sin(a),-.18,2.25*math.cos(a))],.035 if i%5==0 else .018,'iron',6)
for a,l in [(math.radians(12),1.8),(math.radians(120),1.2)]:
    clock.tube([(0,-.25,0),(l*math.sin(a),-.25,l*math.cos(a))],.055,'iron',8)
clock.ring(0,-.3,0,.13,.055,'brass',16)
cm=component('Waterhouse clock dial and hands',clock,False)
for side,rot in [('front',0),('right',math.pi/2),('rear',math.pi),('left',-math.pi/2)]:
    # Local -Y points away from tower centre.
    p=[tcx+5.03*math.sin(rot),48,tcz+5.03*math.cos(rot)]
    if side=='front':p=[tcx,48,tcz-5.03];rot=0
    elif side=='rear':p=[tcx,48,tcz+5.03];rot=math.pi
    elif side=='right':p=[tcx+5.03,48,tcz];rot=math.pi/2
    else:p=[tcx-5.03,48,tcz];rot=-math.pi/2
    # Local -Y at rot0 maps to D +Z; front requires rotation pi.
    rot={'front':math.pi,'rear':0,'right':math.pi/2,'left':-math.pi/2}[side]
    place('Clock face / '+side,cm,p,tower_col,'tower-clocks',rot)
    for i,roman in enumerate(('XII','I','II','III','IV','V','VI','VII','VIII','IX','X','XI')):
        a=TAU*i/12
        cu=bpy.data.curves.new('Clock numeral '+roman,'FONT');cu.body=roman;cu.size=.29;cu.align_x='CENTER';cu.align_y='CENTER';cu.extrude=.008
        ob=bpy.data.objects.new(side+' clock '+roman,cu);tower_col.objects.link(ob);cu.materials.append(materials['iron'])
        M=Matrix.Translation(B(p)) @ Matrix.Rotation(rot,4,'Z')
        # Text local XY is rotated into the clock's XZ face.
        ob.matrix_world=M @ Matrix.Translation((1.84*math.sin(a),-.23,1.84*math.cos(a))) @ Matrix.Rotation(math.pi/2,4,'X')
        chunk_objects['tower-clocks'].append(ob)
portal=Geometry()
for rr,dep,thick in [(2.1,-.05,.16),(2.36,-.18,.11),(2.65,-.08,.12)]:arch(portal,rr,3.6,3.0,dep,thick)
for s in (-1,1):column(portal,s*2.8,0,3.6,1.3)
pm=component('Grand Waterhouse entrance portal',portal)
place('Albert Square grand entrance',pm,[tcx,0,tcz-5.05],tower_col,'tower-portal',math.pi)
for zz in (-1,1):
    for xx in (-1,1):
        place(f'Tower buttress pinnacle {xx} {zz}',library['Crocketed pinnacle'],[tcx+xx*4.9,58,tcz+zz*4.9],tower_col,'tower-pinnacles',0,(1.5,1.5,1.7))
        butt=Geometry();box_world(butt,[tcx+xx*4.5,31,tcz+zz*4.5],[.75,54,.75],0,'light')
        raw_object(f'Tower corner clustered buttress {xx} {zz}',butt,tower_col,'tower-buttresses')
for side in (-1,1):
    for j in (-1,0,1):
        # Tall pointed belfry bays, with dark louvres and Gothic surrounds.
        gg=Geometry();arch(gg,.6,4.9,1.2,-.15,.09)
        gg.relief([(-.6,0)]+pointed(.6,4.9,1.2)+[(.6,0)],0,.12,'iron')
        for z in np.arange(.4,4.7,.28):gg.box((0,-.16,float(z)),(1.1,.16,.07),'oak')
        mast=library.get('Belfry lancet and louvres') or component('Belfry lancet and louvres',gg)
        place(f'Tower belfry {side} {j}',mast,[tcx+j*2.1,54,tcz+side*4.65],tower_col,'tower-belfry',math.pi if side<0 else 0)
        place(f'Tower side belfry {side} {j}',mast,[tcx+side*4.65,54,tcz+j*2.1],tower_col,'tower-belfry',math.pi/2 if side>0 else -math.pi/2)
sp=Geometry()
for yy,rad in [(62,5.1),(65,4.6),(83.8,.20)]:
    for i in range(8):sp.v.append((tcx+rad*math.cos(math.pi/8+TAU*i/8),-(tcz+rad*math.sin(math.pi/8+TAU*i/8)),yy))
for ring in range(2):
    for i in range(8):sp.f.append([ring*8+i,ring*8+(i+1)%8,(ring+1)*8+(i+1)%8,(ring+1)*8+i]);sp.m.append('stone')
sp.cylinder(tcx,-tcz,83.7,85,.10,'brass',10)
for yy in (65,69,73,77,81):
    rad=4.6*(83.8-yy)/(83.8-65)+.12
    pts=[(tcx+rad*math.cos(math.pi/8+TAU*i/8),-(tcz+rad*math.sin(math.pi/8+TAU*i/8)),yy) for i in range(9)]
    sp.tube(pts,.065,'lead',6)
raw_object('Octagonal spire and lead bands - finial at 85 m',sp,tower_col,'tower-spire')
for i in range(8):
    a=TAU*i/8
    place(f'Spire gabled opening {i}',library['Gabled dormer'],[tcx+4.25*math.cos(a),65,tcz+4.25*math.sin(a)],tower_col,'tower-spire-dormers',math.pi/2-a,(.55,.55,.55))

# Original Crazy88 geometry remains linked into both editions.
kit_records=[];kit_manifest={a['asset_id']:a for a in json.loads((ROOT/'manifest.json').read_text())['assets']}
kit_cache={}
for k in layout1['kit_instances']:
    if k['asset']=='ARCH_Point':continue # custom layered portal/arcades supersede generic pilot arches
    asset=k['asset'];e=next(e for e in world1['Entities'] if e['id']==k['id'])
    if asset not in kit_cache:
        with bpy.data.libraries.load(str(ROOT/kit_manifest[asset]['source']),link=False) as (src,dst):dst.objects=[asset]
        ob=dst.objects[0];kit_cache[asset]=ob.data;bpy.data.objects.remove(ob,do_unlink=True)
        for j in range(len(kit_cache[asset].materials)):kit_cache[asset].materials[j]=materials['stone']
    mesh=kit_cache[asset];ob=bpy.data.objects.new('Original Crazy88 / '+e['name'],mesh);details_col.objects.link(ob)
    lo=Vector([min(v.co[i] for v in mesh.vertices) for i in range(3)]);hi=Vector([max(v.co[i] for v in mesh.vertices) for i in range(3)])
    size=Vector((e['dimensions']['x'],e['dimensions']['z'],e['dimensions']['y']))
    scale=[size[i]/max(hi[i]-lo[i],.00001) for i in range(3)]
    ob.matrix_world=Matrix.Translation(B([e['position'][q] for q in 'xyz'])) @ Matrix.Diagonal((*scale,1)) @ Matrix.Translation(-(hi+lo)/2)
    ob['crazy88_asset']=asset;chunk_objects['crazy88-reused'].append(ob);kit_records.append(dict(asset=asset,source=kit_manifest[asset]['source']))
for m in list(bpy.data.materials):
    if m not in materials.values():
        m.use_fake_user=False
        if m.users==0:bpy.data.materials.remove(m)
for image in list(bpy.data.images):
    if image.users==0 and image.type!='RENDER_RESULT':bpy.data.images.remove(image)

# Practical architectural lighting with matching DarkRide point lights.
def light(name,p,power=350,color=(1,.72,.40),radius=1.5):
    ld=bpy.data.lights.new(name,'POINT');ld.energy=power;ld.color=color;ld.shadow_soft_size=radius
    ob=bpy.data.objects.new(name,ld);lights_col.objects.link(ob);ob.location=B(p)
    entity(name,'Light',p,[20,20,20],color=dict(zip(('red','green','blue'),[int(v*255) for v in color])),
        intensity=1.5,falloffRadius=5,isSpotlight=False)
for level in range(3):
    for x in (-33,-13,5,16,35):
        p=[x,LEVELS[level]+3.1,-33.93];light(f'Cross hall lantern L{level} {x}',p,220)
        place(f'Bronze pendant L{level} {x}',library['Bronze lantern'],[x,LEVELS[level]+2.4,-33.93],arcade_floors[level],f'lamps-{level}')
    for z in (-46,-39):light(f'Entrance warm light {level} {z}',[0,LEVELS[level]+3,z],280)
for j in range(4):
    z=hz0+4+j*7
    light(f'Great Hall chandelier light {j}',[hall_x,20,z],1700,(1,.80,.56),2)
    ring=Geometry()
    ring.tube([(hall_x+1.9*math.cos(TAU*i/32),-z+1.9*math.sin(TAU*i/32),20.2) for i in range(33)],.07,'brass',8)
    ring.tube([(hall_x,-z,20.2),(hall_x,-z,29)],.035,'iron',6)
    for k in range(12):
        a=TAU*k/12;ring.cylinder(hall_x+1.9*math.cos(a),-z+1.9*math.sin(a),20.2,20.7,.045,'glow',8)
    raw_object(f'Great Hall chandelier {j}',ring,hall_col,'hall-chandeliers')
for si,s in enumerate(shafts):
    x,z=s['center']
    for level,y in enumerate(LEVELS):light(f'{s["name"]} warm landing {level}',[x,y+3,z],450,(1,.79,.51),1.4)
entity('Standalone daylight environment','Zone',[0,40,0],[150,110,160],shapeType='box',keyLightMode='enabled',
    keyLight=dict(color=dict(red=255,green=238,blue=213),intensity=1.0,direction=vec([.4,-.85,-.3]),castShadows=True),
    ambientLightMode='enabled',ambientLight=dict(ambientIntensity=.5),skyboxMode='enabled',skybox=dict(color=dict(red=147,green=169,blue=189)),hazeMode='disabled',bloomMode='disabled')
world=bpy.data.worlds.new('Soft northern daylight');world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.48,.59,.72,1);world.node_tree.nodes['Background'].inputs[1].default_value=.5;scene.world=world
sun=bpy.data.lights.new('Afternoon daylight','SUN');sun.energy=2.2;sun.angle=.15
ob=bpy.data.objects.new('Afternoon daylight',sun);lights_col.objects.link(ob);ob.rotation_euler=(.5,-.4,-.5)

# Bake only export COPIES, retaining live Mirror modifiers and linked data in master.
deps=bpy.context.evaluated_depsgraph_get();bpy.context.view_layer.update()
export_records=[];model_entities=[];all_geometry_bounds=[];bvh_v=[];bvh_f=[];bvh_ranges=[];temporary_exports=[]
for chunk,objects in sorted(chunk_objects.items()):
    verts=[];faces=[];mats=[];face_mats=[]
    for ob in objects:
        evaluated=ob.evaluated_get(deps)
        mesh=evaluated.to_mesh(preserve_all_data_layers=True,depsgraph=deps)
        if not mesh:continue
        start=len(verts);verts.extend([tuple(ob.matrix_world@v.co) for v in mesh.vertices])
        for p in mesh.polygons:
            faces.append([start+i for i in p.vertices])
            material=mesh.materials[p.material_index] if mesh.materials else materials['stone']
            if material not in mats:mats.append(material)
            face_mats.append(mats.index(material))
        evaluated.to_mesh_clear()
    if not verts:continue
    mesh=bpy.data.meshes.new('EXPORT / '+chunk);mesh.from_pydata(verts,[],faces);mesh.update()
    for m in mats:mesh.materials.append(m)
    for p,mi in zip(mesh.polygons,face_mats):p.material_index=mi
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bad=[f for f in bm.faces if f.calc_area()<1e-10]
    if bad:bmesh.ops.delete(bm,geom=bad,context='FACES_ONLY')
    bm.to_mesh(mesh);bm.free();mesh.update()
    uv=mesh.uv_layers.new(name='Metric_2m').data
    for p in mesh.polygons:
        axis=max(range(3),key=lambda i:abs(p.normal[i]));axes=[i for i in range(3) if i!=axis]
        for li in p.loop_indices:
            v=mesh.vertices[mesh.loops[li].vertex_index].co;uv[li].uv=(v[axes[0]]/2,v[axes[1]]/2)
    low=Vector([min(v.co[i] for v in mesh.vertices) for i in range(3)]);high=Vector([max(v.co[i] for v in mesh.vertices) for i in range(3)])
    center=(low+high)/2;dims=high-low
    # Accumulate exact geometry for collision/headroom checks before recentering.
    base=len(bvh_v);face_start=len(bvh_f);bvh_v.extend([tuple(v.co) for v in mesh.vertices]);bvh_f.extend([[base+i for i in p.vertices] for p in mesh.polygons]);bvh_ranges.append((face_start,len(bvh_f),chunk))
    for v in mesh.vertices:v.co-=center
    exp=bpy.data.objects.new('EXPORT / '+chunk,mesh);scene.collection.objects.link(exp)
    bpy.ops.object.select_all(action='DESELECT');exp.select_set(True);bpy.context.view_layer.objects.active=exp
    path=HERE/'models'/(chunk+'.fbx')
    bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',global_scale=1,
        apply_unit_scale=True,use_mesh_modifiers=False,use_triangles=False,bake_anim=False,path_mode='COPY',embed_textures=True,mesh_smooth_type='FACE')
    mesh.calc_loop_triangles();tri=len(mesh.loop_triangles)
    export_records.append(dict(name=chunk,file='models/'+path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size,
        triangles=tri,center=D(center),dimensions=[dims.x,dims.z,dims.y],source_instances=len(objects),materials=[m.name for m in mats],removed_degenerate=len(bad)))
    e=entity('Model / '+chunk,'Model',D(center),[max(.001,dims.x),max(.001,dims.z),max(.001,dims.y)],
        modelURL='file:///home/dangr/ROBOTDOLLY-Crazy88/scenes/manchester-town-hall-phase2/models/'+path.name,
        shapeType='none',userData=json.dumps(dict(project='manchester-town-hall-phase2',chunk=chunk)))
    model_entities.append(e)
    all_geometry_bounds.append(dict(chunk=chunk,min=[low.x,low.z,-high.y],max=[high.x,high.z,-low.y]))
    # Keep export datablocks alive until the batch finishes: Blender 4.5's FBX
    # wrapper cache can retain a just-freed mesh between consecutive exports.
    temporary_exports.append((exp,mesh))
    print('EXPORTED',chunk,tri,flush=True)

for exp,mesh in temporary_exports:
    bpy.data.objects.remove(exp,do_unlink=True);bpy.data.meshes.remove(mesh)

# Direct geometry-based stair headroom, separate from native collision checks.
tree=BVHTree.FromPolygons(bvh_v,bvh_f,all_triangles=True)
headroom=[]
headroom_samples=0
for s in stair_data:
    for tread in s['treads']:
        for radius in (2.35,2.95,3.55):
            for t in (.25,.5,.75):
                angle=tread['angle0']+(tread['angle1']-tread['angle0'])*t
                sample=[s['center'][0]+radius*math.cos(angle),tread['top'],s['center'][1]+radius*math.sin(angle)]
                p=B(sample)+Vector((0,0,.025));headroom_samples+=1
                loc,normal,face,dist=tree.ray_cast(p,Vector((0,0,1)),2.0)
                if loc is not None:headroom.append(dict(stair=s['name'],sample=sample,clearance=dist,chunk=next((c for lo,hi,c in bvh_ranges if lo<=face<hi),'unknown')))
sky_checks=[]
for court in layout1['courtyards']:
    x=sum(p[0] for p in court['polygon'])/len(court['polygon']);z=sum(p[1] for p in court['polygon'])/len(court['polygon'])
    loc,normal,face,dist=tree.ray_cast(B([x,.04,z]),Vector((0,0,1)),90)
    sky_checks.append(dict(court=court['name'],open_to_sky=loc is None,obstruction_height=None if loc is None else loc.z))
hp=[hall_x,12.04,(hz0+hz1)/2]
hall_hit=tree.ray_cast(B(hp),Vector((0,0,1)),7.)[0]

component_records=[]
for name,master in library.items():
    component_records.append(dict(name=name,mesh=master.data.name,instances=component_usage[name],
        mirror=any(m.type=='MIRROR' for m in master.modifiers),parameters=master['construction']))
dump('component-library.json',dict(components=component_records,design='Edit master mesh once; linked copies and live Mirror propagate changes; export bakes copies only.'))
bpy.data.libraries.write(str(HERE/'gothic-component-library.blend'),{library_col},fake_user=True)
dump('model-manifest.json',dict(models=export_records,triangles=sum(r['triangles'] for r in export_records),bytes=sum(r['bytes'] for r in export_records),
    generation_inputs={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in (HERE/'generate_phase2.py',HERE/'component_library.py',PHASE1/'layout.json',PHASE1/'geometry.json')}))
dump('manchester-town-hall-phase2-v139.json',dict(Version=139,Entities=native))
layout=copy.deepcopy(layout1)
layout.update(project='Manchester Town Hall Phase 2 - Modular Gothic',floors=floor_specs,shafts=shafts,stairs=stair_data,
    collision_boxes=[dict(id=e['id'],name=e['name'],p=[e['position'][k] for k in 'xyz'],d=[e['dimensions'][k] for k in 'xyz'],angle=math.degrees(2*math.atan2(e['rotation']['y'],e['rotation']['w']))) for e in native if e['type']=='Box'],
    roof_patches=roof_patches,facade_bays=facade_positions,arcades=arcade_placements,omitted_arcade_bays=omitted_arcades,kit_instances=kit_records,
    changes=['Circular 4.18m-radius openings replace dogleg rectangles at the same three historic centres.',
             'Two sweeping curved flights per storey and broad 30-degree full/half landings.',
             'Planar roof pitches with exact inset intersections; central low lead roofs and Great Hall gable.',
             'Upper-floor primary datums, 97 room references, three court traces and hall upper void retained.'])
dump('layout.json',layout)
dump('geometry-validation.json',dict(headroom_failures=headroom,stair_samples=headroom_samples,
    courtyard_sky_checks=sky_checks,hall_attic_void_ray_clear=hall_hit is None,
    bounds=all_geometry_bounds,component_count=len(library),linked_instances=len(instances),model_count=len(export_records),
    original_kit_sources=kit_records,ground_y=0,tower_finial_y=85))

# Six review cameras, including actual avatar-eye-height interiors.
camera_specs={
    'frontage':([0,38,-190],[0,40,-38],40,'PERSP'),
    'entrance':([0,1.7,-48],[0,2.7,-34],22,'PERSP'),
    'staircase':([-20.65+2.4,1.7,-28.52-5.6],[-20.65,3.4,-28.52],20,'PERSP'),
    'hall':([hall_x,13.7,hz0+2.6],[hall_x,21,hz1-1],18,'PERSP'),
    'aerial':([110,135,-140],[0,4,0],145,'ORTHO'),
    'exterior':([122,108,-143],[0,31,0],36,'PERSP')}
scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.render.resolution_x=1400;scene.render.resolution_y=1050;scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
scene.render.image_settings.file_format='PNG'
camera_data=bpy.data.cameras.new('Architectural review camera');camera=bpy.data.objects.new('Architectural review camera',camera_data);lights_col.objects.link(camera);scene.camera=camera
for name,(p,target,lens,kind) in camera_specs.items():
    camera.location=B(p);camera.rotation_euler=(B(target)-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type=kind
    if kind=='ORTHO':camera.data.ortho_scale=lens
    else:camera.data.lens=lens
    hidden=[]
    if name=='aerial':
        hidden=[roof_col,tower_col,floors[3],facade_floors[3],arcade_floors[2]]
        for c in hidden:c.hide_render=True
    if not args.no_render and (args.preview=='all' or name==args.preview):
        scene.render.filepath=str(HERE/'previews'/(name+'.png'));bpy.ops.render.render(write_still=True)
        print('RENDERED',name,flush=True)
    for c in hidden:c.hide_render=False
camera.location=B(camera_specs['exterior'][0]);camera.rotation_euler=(B(camera_specs['exterior'][1])-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='PERSP';camera.data.lens=36
for screen in bpy.data.screens:
    for ar in screen.areas:
        if ar.type=='VIEW_3D':ar.spaces.active.clip_end=2000;ar.spaces.active.region_3d.view_distance=165;ar.spaces.active.region_3d.view_location=(0,0,25)
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'manchester-town-hall-phase2.blend'))
print('PHASE 2 BUILD FINISHED',len(native),'entities',sum(r['triangles'] for r in export_records),'triangles',flush=True)
