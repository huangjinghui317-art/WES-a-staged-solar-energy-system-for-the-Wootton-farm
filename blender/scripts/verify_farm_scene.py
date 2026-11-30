import bpy
from math import isclose
s=bpy.context.scene
wanted=['01 Site overview','02 Array and inverter','03 Service yard']
assert s.camera.name==wanted[0]
views=bpy.data.collections['Capture cameras | three report views']
assert sorted(o.name for o in views.objects)==wanted
assert all(o.type=='CAMERA' and o.data.type=='PERSP' for o in views.objects)
assert (s.render.resolution_x,s.render.resolution_y)==(1920,1080)
ns=[f'{row}{i:02d} module' for row in 'AB' for i in range(1,7)]
for key in ns:
    obj=bpy.data.objects[key]
    p=[v.co for v in obj.data.vertices]
    assert isclose((p[0]-p[1]).length,1.90,abs_tol=.003)
    assert isclose((p[1]-p[2]).length,1.18,abs_tol=.003)
assert {bpy.data.objects[n]['array string'] for n in ns}=={'A','B'}
for col in ['Site | terrain and access','Site | building and plant detail','Site | trees and understory']:
    assert len(bpy.data.collections[col].objects)>0
print(f'FARM_VERIFIED: {len(ns)} PV modules, {len(views.objects)} named screenshot cameras, {len(s.objects)} scene objects')
