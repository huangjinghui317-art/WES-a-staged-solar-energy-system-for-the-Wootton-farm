import bpy
from math import isclose
names={f'{row}{i:02d} module' for row in 'AB' for i in range(1,7)}
assert all(n in bpy.data.objects for n in names)
assert len({bpy.data.objects[n]['array string'] for n in names})==2
for n in names:
    v=[p.co for p in bpy.data.objects[n].data.vertices]
    assert isclose((v[0]-v[1]).length,1.90,abs_tol=.003)
    assert isclose((v[1]-v[2]).length,1.18,abs_tol=.003)
assert len(bpy.data.cameras)==4 and all(c.type=='ORTHO' for c in bpy.data.cameras)
assert all(len(bpy.data.collections[key].objects)>0 for key in ('DC','AC','Hydraulic','Signal','Standby'))
print(f'VERIFIED_MODEL modules={len(names)} cameras={len(bpy.data.cameras)} objects={len(bpy.data.objects)}')
