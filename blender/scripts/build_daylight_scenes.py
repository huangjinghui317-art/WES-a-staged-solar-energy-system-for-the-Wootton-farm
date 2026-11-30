from pathlib import Path
import sys
from math import sin,cos,tan,pi,radians
from mathutils import Vector,Matrix
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from solar_cases import CASE,horizon

base=bpy.context.scene
dest=Path(sys.argv[sys.argv.index('--')+1])
qa=dest.parent/'previews'
qa.mkdir(exist_ok=True)
rootcols=[col for col in base.collection.children if col.name in {'Building section','String A | 6 × 500 W','String B | 6 × 500 W','Mounting rails and feet','DC routes and dual-MPPT inverter'}]
assert len(rootcols)==5,[c.name for c in base.collection.children]
observers=bpy.data.collections.new('Views | roof and P2 hemispherical camera')
site=bpy.data.collections.new('Shared terrain | conceptual obstacle horizon')
def mat(name,l,rough=.8,emission=False):
    d=bpy.data.materials.new(name);d.diffuse_color=(l,l,l,1)
    d.use_nodes=True
    if emission:
        n=d.node_tree.nodes.new('ShaderNodeEmission');n.inputs['Color'].default_value=(l,l,l,1);n.inputs['Strength'].default_value=5.2
        d.node_tree.links.new(n.outputs[0],d.node_tree.nodes.get('Material Output').inputs['Surface'])
    else:
        n=d.node_tree.nodes.get('Principled BSDF')
        n.inputs['Base Color'].default_value=(l,l,l,1)
        n.inputs['Roughness'].default_value=rough
    return d
ground=mat('Terrain | light graphite',.50)
edge=mat('Horizon | graphite',.050)
skydisk=mat('Visible sun | white disk',1,emission=True)
def mesh(name,verts,faces,col,material):
    d=bpy.data.meshes.new(name);d.from_pydata(verts,[],faces);d.update()
    o=bpy.data.objects.new(name,d);col.objects.link(o);d.materials.append(material)
    return o

def box(name,center,scale,coll,d):
    x,y,z=center;dx,dy,dz=[a/2 for a in scale]
    v=[(x+i*dx,y+j*dy,z+k*dz) for i,j,k in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    return mesh(name,v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],coll,d)

P2=Vector((0,2.36-2.68*cos(radians(30)),2.25+2.68*sin(radians(30))+1.72))
ground_plane=mesh('Survey terrain',[(-130,-130,0),(130,-130,0),(130,130,0),(-130,130,0)],[(0,1,2,3)],site,ground)
box('Base supporting the conceptual roof section',(0,.0,.52),(8.37,4.69,1.04),site,ground)

# Ring is the same in all eight scenes. Its rim reproduces the example h(az) from P2.
samples=720
verts=[]
for j in range(samples):
    a=-180+j*.5; ang=radians(a)
    ridge_h=P2.z+36*tan(radians(horizon(a)))
    for radius,z in [(26,0),(36,ridge_h),(51,ridge_h*.48),(67,0)]:
        verts.append((P2.x+radius*sin(ang),P2.y+radius*cos(ang),z))
faces=[]
for j in range(samples):
    k=(j+1)%samples
    for band in range(3): faces.append((j*4+band,k*4+band,k*4+band+1,j*4+band+1))
ridge=mesh('Synthetic horizon profile | fitted at P2',verts,faces,site,edge)

def camera(name,loc,target):
    d=bpy.data.cameras.new(name)
    o=bpy.data.objects.new(name,d)
    observers.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    return o,d

roof,roof_d=camera('Roof overview',(13.3,14.5,11.0),(0,0,2.36))
roof_d.type='ORTHO';roof_d.ortho_scale=13.32;roof_d.passepartout_alpha=1
probe,probe_d=camera('P2 horizon | 180 deg',P2,P2+Vector((0,0,1)))
# Image top points to true north. Blender camera axes are local +X right, +Y up, -Z forward.
# Looking from below the hemisphere, east is shown on the left; the diagram uses a north-up mirrored projection.
probe.rotation_euler=Matrix(((-1,0,0),(0,1,0),(0,0,-1))).to_euler()
probe_d.type='PANO';probe_d.panorama_type='FISHEYE_EQUIDISTANT';probe_d.fisheye_fov=pi
probe_d.passepartout_alpha=1
probe_d.clip_end=120

def make_disc(scene,col,d):
    s=Vector(d['direction'])
    centre=P2+65*s
    axis=Vector((0,0,1)).cross(s).normalized()
    other=s.cross(axis).normalized()
    radius=.76
    verts=[centre+radius*(cos(j/64*2*pi)*axis+sin(j/64*2*pi)*other) for j in range(64)]
    o=mesh('Sun disk | visual marker',verts,[tuple(range(64))],col,skydisk)
    o.visible_diffuse=False;o.visible_glossy=False;o.visible_shadow=False;o.visible_transmission=False;o.visible_volume_scatter=False
    return o

scenes=[]
for case in CASE:
    name=f"{case['id']:02d} {case['time']} {case['name']}"
    scene=bpy.data.scenes.new(name)
    for c in [*rootcols,site,observers]:scene.collection.children.link(c)
    scene.camera=roof
    scene.unit_settings.system='METRIC';scene.unit_settings.length_unit='METERS'
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=14;scene.cycles.preview_samples=12
    scene.cycles.use_denoising=True;scene.cycles.use_preview_denoising=True
    scene.cycles.max_bounces=4;scene.cycles.diffuse_bounces=2
    scene.render.resolution_x=1680;scene.render.resolution_y=1160;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.film_transparent=False
    scene.view_settings.view_transform='AgX'
    scene.render.threads_mode='FIXED';scene.render.threads=8
    sky=bpy.data.worlds.new(name+' | diffuse sky')
    sky.use_nodes=True
    sky.node_tree.nodes.get('Background').inputs['Color'].default_value=(1,1,1,1)
    sky.node_tree.nodes.get('Background').inputs['Strength'].default_value=case['sky'] if case['id']!=8 else .012
    scene.world=sky
    lighting=bpy.data.collections.new(name+' | sunlight')
    scene.collection.children.link(lighting)
    if case['el']>0:
        sd=bpy.data.lights.new('Direct sunlight','SUN')
        sd.energy=case['direct'];sd.angle=radians(.53)
        so=bpy.data.objects.new('Sun | modelled bearing',sd)
        lighting.objects.link(so);so.location=P2+15*Vector(case['direction'])
        so.rotation_euler=(-Vector(case['direction'])).to_track_quat('-Z','Y').to_euler()
        make_disc(scene,lighting,case)
    scene['Solar time']=case['time']
    scene['Solar azimuth (deg east of true north)']=round(case['az'],2)
    scene['Solar elevation (deg)']=round(case['el'],2)
    scene['Synthetic obstruction at P2 (deg)']=round(case['horizon'],2)
    scene['Direct beam at P2']=case['beam']
    scene['Acquisition check (illustrative)']=case['cv']
    scenes.append(scene)

bpy.context.window.scene=scenes[3]
for scene in list(bpy.data.scenes):
    if scene not in scenes:bpy.data.scenes.remove(scene)
readme=bpy.data.texts.new('WES | Screenshot guide and assumptions')
readme.write("""WES A3A / EIGHT TIME SCENES
Pick a scene using the top bar. Use Rendered viewport shading or Render Image (F12).
Roof overview is the matched camera in all eight scenes. Under Scene > Camera, choose
P2 horizon | 180 deg to inspect the synthetic sky through a 180-degree equidistant lens.
For a stand-alone circular view, make X and Y equal in Output Properties before rendering.
North is up in the lens image.

All scenes link the same 6 kWp roof mesh and modelled obstruction ring. Only the solar
direction, direct-light availability and ambient sky strength change. Below 0 degrees
there is no sunlight lamp. The survey viewpoint clears the modelled roof and sees
only the synthetic terrain horizon above horizontal. Brightness settings illustrate low light and daylight, not
calibrated exposure or irradiance. East/west structures block the low sun at P2.

Times are local apparent solar time on an idealised equinox, latitude 32.32 S and
declination 0 degrees. Elevations are geometric, with no refraction. The site horizon
is synthetic. Time values are not NSW clock times. Foliage, cloud, lens flare and
metered output are not simulated. Check field images for clip/noise or moving branches.

Solar-position reference: https://midcdmz.nlr.gov/spa/
""")
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            s=area.spaces.active
            s.overlay.show_overlays=False
            s.shading.type='RENDERED'
            s.region_3d.view_perspective='CAMERA'
            s.region_3d.view_camera_zoom=1
        elif area.type=='PROPERTIES':
            area.spaces.active.context='SCENE'
assert len(bpy.data.scenes)==8
assert sum(o.type=='LIGHT' for o in scenes[0].objects)==0
assert sum(o.type=='LIGHT' for o in scenes[3].objects)==1
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)

