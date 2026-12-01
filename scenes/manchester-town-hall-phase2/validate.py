"""Offline Phase 2 schema, preservation, collision, navigation and budget audit."""
import collections
import hashlib
import json
import math
from pathlib import Path
import uuid

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]


class Index:
    def __init__(self,entities):
        self.grid=collections.defaultdict(list);self.boxes=[]
        for e in entities:
            if e['type']!='Box' or e.get('collisionless',True):continue
            p=[e['position'][k] for k in 'xyz'];d=[e['dimensions'][k] for k in 'xyz']
            a=2*math.atan2(e['rotation']['y'],e['rotation']['w']);c,s=math.cos(a),math.sin(a)
            box=dict(p=p,d=d,c=c,s=s,name=e['name'],id=e['id']);self.boxes.append(box)
            rx=(abs(c)*d[0]+abs(s)*d[2])/2;rz=(abs(s)*d[0]+abs(c)*d[2])/2
            for x in range(math.floor((p[0]-rx-.5)/4),math.floor((p[0]+rx+.5)/4)+1):
                for z in range(math.floor((p[2]-rz-.5)/4),math.floor((p[2]+rz+.5)/4)+1):self.grid[x,z].append(box)
    def candidates(self,p):return self.grid[math.floor(p[0]/4),math.floor(p[1]/4)]
    def contains(self,b,p,pad=0):
        x,z=p[0]-b['p'][0],p[1]-b['p'][2]
        return abs(b['c']*x-b['s']*z)<b['d'][0]/2+pad and abs(b['s']*x+b['c']*z)<b['d'][2]/2+pad
    def support(self,p,y):return any(abs(b['p'][1]+b['d'][1]/2-y)<.02 and self.contains(b,p,.002) for b in self.candidates(p))
    def blockers(self,p,y,height=1.8,pad=.22):
        return [b['name'] for b in self.candidates(p) if b['p'][1]+b['d'][1]/2>y+.025 and b['p'][1]-b['d'][1]/2<y+height and self.contains(b,p,pad)]


def validate(world=None,layout=None):
    world=world or json.loads((HERE/'manchester-town-hall-phase2-v139.json').read_text())
    layout=layout or json.loads((HERE/'layout.json').read_text())
    manifest=json.loads((HERE/'model-manifest.json').read_text())
    geometry=json.loads((HERE/'geometry-validation.json').read_text())
    components=json.loads((HERE/'component-library.json').read_text())['components']
    old=json.loads((ROOT/'scenes/manchester-town-hall/layout.json').read_text())
    checks={};failures=[]
    def check(name,ok,detail=None):
        checks[name]=dict(status='PASS' if ok else 'FAIL',detail=detail)
        if not ok:failures.append(name)
    entities=world['Entities'];ids={e['id']:e for e in entities}
    check('version_139',world['Version']==139)
    check('unique_ids',len(ids)==len(entities),len(entities))
    try:
        for e in entities:uuid.UUID(e['id'])
        valid=True
    except ValueError:valid=False
    check('valid_uuid_ids',valid)
    check('finite_positive_placements',all(all(math.isfinite(e['position'][k]) and math.isfinite(e['dimensions'][k]) and e['dimensions'][k]>0 for k in 'xyz') and abs(sum(e['rotation'][k]**2 for k in 'xyzw')-1)<1e-5 for e in entities))
    check('parent_closure',all('parentID' not in e or e['parentID'] in ids for e in entities))
    check('all_static',all(not e.get('dynamic') for e in entities))
    check('four_floor_elevations',[f['elevation'] for f in layout['floors']]==[0,5,12,19])
    check('historic_footprint_and_three_courts_preserved',layout['floors'][0]['outer']==old['floors'][0]['outer'] and layout['courtyards']==old['courtyards'] and len(layout['courtyards'])==3)
    check('97_rooms_and_hall_volume_preserved',layout['rooms']==old['rooms'] and len(layout['rooms'])==97 and layout['hall']==old['hall'])
    check('historic_stair_centres_preserved',[s['center'] for s in layout['shafts']]==[s['center'] for s in old['shafts']])
    check('aligned_circular_openings',all(len(s['opening'])==64 and all(s['opening'] in layout['floors'][i]['holes'] for i in (1,2,3)) for s in layout['shafts']))
    check('hall_attic_void',layout['hall']['polygon'] in layout['floors'][3]['holes'])
    check('all_courts_open_in_floor_data',all(all(c['polygon'] in f['holes'] for f in layout['floors']) for c in layout['courtyards']))
    check('roof_patches_planar',bool(layout['roof_patches']) and all(p['planar'] for p in layout['roof_patches']))
    check('nine_curved_floor_connections',len(layout['stairs'])==9 and collections.Counter(s['from_level'] for s in layout['stairs'])=={0:3,1:3,2:3})
    check('actual_geometry_stair_headroom',not geometry['headroom_failures'],dict(samples=geometry['stair_samples'],failures=geometry['headroom_failures'][:18]))
    check('actual_geometry_courts_open_to_sky',all(c['open_to_sky'] for c in geometry.get('courtyard_sky_checks',[])) and len(geometry.get('courtyard_sky_checks',[]))==3,geometry.get('courtyard_sky_checks'))
    check('actual_geometry_hall_upper_volume_clear',geometry.get('hall_attic_void_ray_clear') is True)
    index=Index(entities);stair_errors=[]
    for stair in layout['stairs']:
        y0=layout['floors'][stair['from_level']]['elevation'];y1=layout['floors'][stair['to_level']]['elevation']
        if not .14<=stair['riser']<=.18 or stair['minimum_walking_going']<.28:stair_errors.append(stair['name']+' proportions')
        if len(stair['treads'])!=stair['risers']:stair_errors.append(stair['name']+' tread count')
        previous=y0
        for i,t in enumerate(stair['treads']):
            if abs(t['top']-previous-stair['riser'])>1e-6:stair_errors.append(stair['name']+' uneven rise')
            previous=t['top']
            if not all(x in ids for x in t['proxy_ids']):stair_errors.append(stair['name']+' missing collision slice')
            sample=t['sample'];point=[sample[0],sample[2]]
            if not index.support(point,t['top']):stair_errors.append(stair['name']+f' unsupported tread {i}')
        if abs(previous-y1)>1e-6:stair_errors.append(stair['name']+' elevation')
    check('curved_treads_proportions_support_and_datums',not stair_errors,stair_errors[:24])
    nav=[]
    for f in layout['floors']:
        level=f['level'];y=f['elevation'];cache={};step=.5
        def walk(cell):
            if cell not in cache:
                p=[cell[0]*step,cell[1]*step];cache[cell]=index.support(p,y) and not index.blockers(p,y)
            return cache[cell]
        def nearest(p):
            x,z=round(p[0]/step),round(p[1]/step)
            candidates=[(x+a,z+b) for a in range(-2,3) for b in range(-2,3)]
            candidates.sort(key=lambda c:math.dist([c[0]*step,c[1]*step],p))
            return next((c for c in candidates if walk(c) and math.dist([c[0]*step,c[1]*step],p)<.8),None)
        start=nearest(layout['shafts'][0]['landing_point']);seen={start} if start else set();q=collections.deque(seen)
        while q:
            a=q.popleft()
            for c in ((a[0]+1,a[1]),(a[0]-1,a[1]),(a[0],a[1]+1),(a[0],a[1]-1)):
                if c not in seen and walk(c):seen.add(c);q.append(c)
        targets=[(r['name'],r['point']) for r in layout['rooms'] if r['level']==level]+[(s['name'],s['landing_point']) for s in layout['shafts']]
        if level==0:targets.append(('Arrival',[layout['arrival']['position']['x'],layout['arrival']['position']['z']]))
        bad=[name for name,p in targets if nearest(p) not in seen]
        nav.append(dict(level=level,reachable_cells=len(seen),unreachable=bad))
    check('all_rooms_arrivals_and_stairs_connected',not any(n['unreachable'] for n in nav),nav)
    missing=[];modelnames={}
    for m in manifest['models']:
        file=HERE/m['file'];modelnames[file.name]=m
        if not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest()!=m['sha256']:missing.append(m['file'])
        elif file.read_bytes()[:21]!=b'Kaydara FBX Binary  \x00':missing.append(m['file']+' FBX signature')
    badurls=[]
    for e in entities:
        if e['type']!='Model':continue
        filename=e['modelURL'].rsplit('/',1)[-1]
        if filename not in modelnames or not e['modelURL'].startswith('file:///home/dangr/ROBOTDOLLY-Crazy88/scenes/manchester-town-hall-phase2/models/'):badurls.append(e['name'])
    check('all_models_bundled_and_hashed',not missing,missing)
    check('model_urls_resolve_to_bundled_files',not badurls,badurls)
    check('small_reusable_mirrored_library',len(components)<30 and sum(c['mirror'] for c in components)>=10 and max(c['instances'] for c in components)>100,
        dict(definitions=len(components),mirrored=sum(c['mirror'] for c in components),instances=sum(c['instances'] for c in components)))
    # The tower finial has an exact known datum; every export also records dimensions.
    tallest=max(m['center'][1]+m['dimensions'][1]/2 for m in manifest['models'])
    check('tower_85_metres',abs(tallest-85)<.01,tallest)
    low=[min(m['center'][i]-m['dimensions'][i]/2 for m in manifest['models'] if m['name']!='entrance-apron') for i in range(3)]
    high=[max(m['center'][i]+m['dimensions'][i]/2 for m in manifest['models'] if m['name']!='entrance-apron') for i in range(3)]
    check('placement_bounds_and_origin',abs(low[0]+high[0])<1.6 and abs(low[2]+high[2])<1.6 and high[0]-low[0]<100 and high[2]-low[2]<116,dict(min=low,max=high))
    check('outputs_match_generator_and_layout_inputs',all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==sha for p,sha in manifest.get('generation_inputs',{}).items()) and bool(manifest.get('generation_inputs')))
    check('rendering_and_entity_budgets',len(entities)<=8500 and len(manifest['models'])<=160 and manifest['triangles']<=3200000,
        dict(entities=len(entities),models=len(manifest['models']),triangles=manifest['triangles'],fbx_bytes=manifest['bytes'],
             limits=dict(entities=8500,models=160,triangles=3200000)))
    baseline=json.loads((HERE/'protected-sources.json').read_text())
    changed=[p for p,sha in baseline.items() if not (ROOT/p).is_file() or hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=sha]
    check('phase1_and_all_existing_sources_unchanged',not changed,dict(files=len(baseline),changed=changed))
    previews=['frontage','entrance','staircase','hall','aerial','exterior']
    check('six_required_previews_present',all((HERE/'previews'/(n+'.png')).is_file() for n in previews),previews)
    check('editable_blender_and_library_saved',(HERE/'manchester-town-hall-phase2.blend').is_file() and (HERE/'gothic-component-library.blend').is_file())
    return dict(status='PASS' if not failures else 'FAIL',offline_only=True,checks=checks,failures=failures,
        viewer_tests=['Local FBX and embedded tile textures must load on the importing client; no assets hosted.',
            'Avatar step-up on curved tread proxies, inside/outside walking lines, landings and rail collisions.',
            'Actual client material appearance, lighting, transparency, culling, FPS and physics load.'])


if __name__=='__main__':
    result=validate();(HERE/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['status'])
    for name,check in result['checks'].items():
        if check['status']=='FAIL':print(name,json.dumps(check['detail'])[:6000])
    raise SystemExit(0 if result['status']=='PASS' else 1)
