"""Create the editable assembly with four orthographic cameras."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from geometry import scene, ROUTES

output=Path(sys.argv[sys.argv.index('--')+1])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
sc.unit_settings.length_unit='METERS'
collections={}
for name in ['House','PV','Processing','Service','Water','Electrical','Foundation','Provision','DC','AC','Hydraulic','Signal','Standby','Cameras']:
    group=bpy.data.collections.new(name)
    sc.collection.children.link(group); collections[name]=group

def shade(name,gray):
    mat=bpy.data.materials.new(name); mat.diffuse_color=(gray,gray,gray,1)
    return mat
solid=shade('Chalk white',.95); tracing=shade('Graphite',.08); surface=shade('Slate',.28)

def trace(name,col,verts,thickness=.012,mat=tracing):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.bevel_resolution=1;data.bevel_depth=thickness
    spl=data.splines.new('POLY');spl.points.add(len(verts)-1)
    for v,p in zip(verts,spl.points):p.co=(*v,1)
    obj=bpy.data.objects.new(name,data); collections[col].objects.link(obj); obj.data.materials.append(mat)
    return obj

for part in scene():
    if not part.faces:
        trace(part.name,part.group,part.vertices,.012 if part.weight>.34 else .006)
        continue
    mesh=bpy.data.meshes.new(part.name); mesh.from_pydata(part.vertices,[],part.faces);mesh.update()
    obj=bpy.data.objects.new(part.name,mesh); collections[part.group].objects.link(obj)
    obj.data.materials.append(surface if part.group=='PV' and part.name.endswith('module') else solid)
    if part.name.endswith('module'):
        obj['design module power W']=500
        obj['array string']='A' if part.name.startswith('A') else 'B'
for key,paths in ROUTES.items():
    col={'dc':'DC','ac':'AC','water':'Hydraulic','signal':'Signal','reserve':'Standby'}[key]
    for idx,verts in enumerate(paths,1):trace(f'{col} route {idx:02d}',col,verts,.020 if key in ('water','ac') else .012)

def camera(label,target,direction,size):
    camdata=bpy.data.cameras.new(label);camdata.type='ORTHO';camdata.ortho_scale=size
    camera=bpy.data.objects.new(label,camdata);collections['Cameras'].objects.link(camera)
    d=Vector(direction);camera.location=Vector(target)+d.normalized()*44;camera.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();return camera

sc.camera=camera('01 Axonometric',(15.3,11.8,2.1),(.42,1.0,.75),33)
camera('02 Front elevation',(15.4,10.3,2.0),(0,-1,0),31)
camera('03 Right elevation',(15.4,12.5,2.0),(1,0,0),25)
camera('04 Roof plan',(15.6,12.0,0),(0,0,1),32)
sc.render.engine='BLENDER_WORKBENCH';sc.render.resolution_x=2200;sc.render.resolution_y=1500;sc.render.resolution_percentage=100
sc.display.shading.light='STUDIO';sc.display.shading.color_type='MATERIAL';sc.display.shading.show_cavity=True
sc.display.shading.show_shadows=True;sc.display.shading.show_object_outline=True
sc.world=bpy.data.worlds.new('Neutral world');sc.world.color=(1,1,1)
sc['model_use']='Concept geometry for option B. Sites, cabinet positions, roof structure and service routes are indicative pending survey.'
sc['plant_ratings']='6 kWp, 12 x 500 W, 2 strings of six. 4.8 kW AC stage. 250 L cylinder candidate.'
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            a.spaces.active.region_3d.view_distance=34
            a.spaces.active.region_3d.view_location=(15.6,11.6,1.3)
            a.spaces.active.region_3d.view_rotation=sc.camera.rotation_euler.to_quaternion()
            a.spaces.active.overlay.show_floor=False
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(output))
print(f'WORKSPACE_MODEL {len(bpy.data.objects)} objects and {len(bpy.data.cameras)} cameras')
