"""Negative scene validation tests; no model/source file is mutated."""
import copy,json,uuid
from pathlib import Path
from validate import validate,HERE

world=json.loads((HERE/'manchester-town-hall-phase2-v139.json').read_text())
layout=json.loads((HERE/'layout.json').read_text())
ns=uuid.UUID('51d9c5e5-1cd8-4b47-a459-c2bfab51b75c')
assert all(e['id']==str(uuid.uuid5(ns,e['name'].removeprefix('MTH Gothic / '))) for e in world['Entities'])
results=[dict(test='stable_name_derived_uuid_ids',status='PASS')]
cases=[]
w=copy.deepcopy(world);w['Entities'].append(copy.deepcopy(w['Entities'][0]));cases.append(('duplicate_id',w,'unique_ids'))
w=copy.deepcopy(world);bad=layout['stairs'][0]['treads'][0]['proxy_ids'][0];w['Entities']=[e for e in w['Entities'] if e['id']!=bad];cases.append(('missing_curved_tread_proxy',w,'curved_treads_proportions_support_and_datums'))
w=copy.deepcopy(world);r=layout['rooms'][0]
w['Entities'].append(dict(id=str(uuid.uuid4()),name='Injected obstruction',type='Box',position=dict(x=r['door'][0],y=1.3,z=r['door'][1]),
    dimensions=dict(x=2.3,y=2.6,z=2.3),rotation=dict(x=0,y=0,z=0,w=1),collisionless=False,dynamic=False))
cases.append(('blocked_room_door',w,'all_rooms_arrivals_and_stairs_connected'))
w=copy.deepcopy(world);next(e for e in w['Entities'] if e['type']=='Model')['modelURL']='file:///missing/not-exported.fbx';cases.append(('missing_model_url',w,'model_urls_resolve_to_bundled_files'))
for name,w,required in cases:
    report=validate(w,layout)
    assert required in report['failures'],(name,report['failures'])
    results.append(dict(test=name,status='PASS',rejected_by=required));print(name,'correctly rejected',flush=True)
(HERE/'regression-results.json').write_text(json.dumps(dict(status='PASS',tests=results),indent=2)+'\n')
print('REGRESSION PASS',len(results))
