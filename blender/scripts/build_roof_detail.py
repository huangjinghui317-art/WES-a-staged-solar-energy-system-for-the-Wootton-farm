from math import cos, sin, radians
from mathutils import Vector
from pathlib import Path
import bpy, sys

DEST=Path(sys.argv[sys.argv.index('--')+1])
TMP=DEST.parent/'previews'; TMP.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
main=bpy.context.scene
main.name='01 Roof and PV Strings'
detail=bpy.data.scenes.new('02 Mounting Cutaway')
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj,do_unlink=True)
black=bpy.data.materials.new('Ink | black')
white=bpy.data.materials.new('Paper | white')
for m,k in [(black,.018),(white,.93)]:
    m.diffuse_color=(k,k,k,1)
    m.use_nodes=True
    node=m.node_tree.nodes.get('Principled BSDF')
    node.inputs['Base Color'].default_value=(k,k,k,1)
    node.inputs['Roughness'].default_value=.74

def group(scene,name):
    c=bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

def mesh(name,verts,faces,col,mat,bevel=0):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces);data.update()
    ob=bpy.data.objects.new(name,data)
    col.objects.link(ob)
    ob.data.materials.append(mat)
    if bevel:
        mod=ob.modifiers.new('Edge break','BEVEL')
        mod.width=bevel;mod.segments=2
        mod=ob.modifiers.new('Face normals','WEIGHTED_NORMAL')
        mod.keep_sharp=True
    return ob

FACES=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def box(name,centre,size,col,mat,tf=lambda x:x,bevel=.009):
    cx,cy,cz=centre
    a,b,c=(x/2 for x in size)
    v=[tf((cx+u*a,cy+v*b,cz+w*c)) for u,v,w in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    a_axis=Vector(v[1])-Vector(v[0])
    b_axis=Vector(v[3])-Vector(v[0])
    c_axis=Vector(v[4])-Vector(v[0])
    faces=FACES if a_axis.cross(b_axis).dot(c_axis)>0 else [tuple(reversed(face)) for face in FACES]
    return mesh(name,v,faces,col,mat,bevel)

def lines(name,paths,col,mat,r=.009):
    d=bpy.data.curves.new(name,'CURVE')
    d.dimensions='3D';d.resolution_u=1;d.bevel_depth=r;d.bevel_resolution=2
    for pts in paths:
        sp=d.splines.new('POLY');sp.points.add(len(pts)-1)
        for p,coord in zip(sp.points,pts):p.co=(*coord,1)
    ob=bpy.data.objects.new(name,d); col.objects.link(ob);ob.data.materials.append(mat)
    return ob

def text(name,s,where,size,col,mat,rotation=(0,0,0),align='CENTER'):
    d=bpy.data.curves.new(name,'FONT')
    d.body=s; d.size=size; d.align_x=align; d.align_y='CENTER'; d.resolution_u=8
    ob=bpy.data.objects.new(name,d); col.objects.link(ob);ob.location=where;ob.rotation_euler=rotation
    ob.data.materials.append(mat);return ob

theta=radians(30)
uv=Vector((0,-cos(theta),sin(theta)))
nn=Vector((0,sin(theta),cos(theta)))
# Positive v runs upslope (towards south). Positive world Y is north.
def transform(p):
    x,v,h=p
    return Vector((x,2.36,2.25))+v*uv+h*nn
def cut(p):
    x,v,h=p
    return Vector((x,1.10,.1))+v*uv+h*nn

def module(name,x,v,h,col,tf):
    w,l=1.18,1.90
    box(name+' / frame',(x,v,h),(w,l,.043),col,white,tf,bevel=.007)
    box(name+' / laminate',(x,v,h+.025),(w-.047,l-.042,.009),col,black,tf,bevel=.0013)
    paths=[]
    for ix in range(1,6):
        a=x-(w-.052)/2+ix*(w-.052)/6
        paths.append([tf((a,v-(l-.050)/2,h+.031)),tf((a,v+(l-.050)/2,h+.031))])
    for iy in range(1,12):
        b=v-(l-.050)/2+iy*(l-.050)/12
        paths.append([tf((x-(w-.052)/2,b,h+.031)),tf((x+(w-.052)/2,b,h+.031))])
    lines(name+' / cell grid',paths,col,white,.0016)

def camera(scene,col,name,loc,look,scale):
    d=bpy.data.cameras.new(name)
    ob=bpy.data.objects.new(name,d);col.objects.link(ob)
    ob.location=loc;ob.rotation_euler=(Vector(look)-ob.location).to_track_quat('-Z','Y').to_euler()
    d.type='ORTHO';d.ortho_scale=scale;d.lens=45;d.passepartout_alpha=1
    scene.camera=ob
    return ob

def setup(scene,nx,ny):
    scene.unit_settings.system='METRIC'
    scene.unit_settings.length_unit='METERS'
    scene.render.engine='BLENDER_WORKBENCH'
    scene.render.resolution_x=nx;scene.render.resolution_y=ny;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.film_transparent=False
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    shade=scene.display.shading
    shade.light='STUDIO';shade.color_type='MATERIAL';shade.background_type='WORLD'
    shade.show_shadows=True;shade.show_cavity=True;shade.cavity_type='BOTH'
    shade.curvature_ridge_factor=.9;shade.curvature_valley_factor=1.16
    shade.cavity_ridge_factor=1.0;shade.cavity_valley_factor=1.10
    shade.show_specular_highlight=False
    shade.show_object_outline=True;shade.object_outline_color=(.11,.11,.11)
    world=bpy.data.worlds.new(scene.name+' White')
    world.color=(1,1,1)
    scene.world=world

setup(main,1720,1240)
s=group(main,'Building section')
arr0=group(main,'String A | 6 × 500 W')
arr1=group(main,'String B | 6 × 500 W')
m=group(main,'Mounting rails and feet')
d=group(main,'DC routes and dual-MPPT inverter')
cam=group(main,'Cameras')
survey=group(main,'Survey points P1 P2 P3 | optional')
# Only the proposed north-facing roof plane and adjacent wall are modelled.
box('Roof backing',(0,2.73,-.044),(8.48,5.46,.196),s,white,transform,bevel=.017)
box('Roof sheet',(0,2.73,.061),(8.49,5.46,.023),s,white,transform,bevel=.008)
for i in range(17):
    x=-4+i*.5
    box(f'Standing seam {i+1:02}',(x,2.73,.084),(.027,5.43,.032),s,white,transform,bevel=.004)
box('North fascia',(0,2.38,2.138),(8.58,.16,.20),s,white)
box('Gutter channel body',(0,2.535,2.10),(8.64,.18,.056),s,black,bevel=.012)
box('Gutter lip',(0,2.612,2.153),(8.64,.032,.112),s,white,bevel=.006)
box('North wall section',(0,2.265,1.55),(8.43,.20,1.00),s,white)
box('Lower wall cut edge',(0,2.267,1.043),(8.46,.206,.049),s,black,bevel=.002)
box('Ridge flashing',(0,5.40,.114),(8.55,.18,.048),s,white,transform)
for x in [-3.96,-2.76,-1.57,-.39,.79,1.98,3.18,3.96]:
    box('Rafter cut end',(x,.40,-.18),(.078,.80,.124),s,black,transform,bevel=.002)
for row,(v,col) in enumerate([(1.71,arr0),(3.65,arr1)]):
    for j in range(6):
        x=(j-2.5)*1.218
        module(f'{chr(65+row)}{j+1:02}',x,v,.237,col,transform)
    for y in (v-.54,v+.54):
        box(f'{chr(65+row)} rail',(0,y,.178),(7.44,.063,.087),m,white,transform,bevel=.006)
        for x in (-3.48,-2.28,-1.14,0,1.14,2.28,3.48):
            box('Foot and pad',(x,y,.12),(.108,.11,.075),m,black,transform,bevel=.005)
        for x in [-3.64,-2.436,-1.218,0,1.218,2.436,3.64]:
            box('Rail clamp',(x,y,.27),(.043,.095,.021),m,white,transform,bevel=.003)
    text(f'String {chr(65+row)} label',chr(65+row),transform((-3.91,v,.10)),.20,d,black,rotation=(theta,0,3.141592653589793))
# Two separate DC paths converge at a dual-input unit on the outside of the wall.
box('DC entry box',(3.91,.44,.125),(.32,.28,.13),d,white,transform)
for k,(name,v) in enumerate([('String A pair',1.71),('String B pair',3.65)]):
    xa=3.79+k*.17
    route=[transform(p) for p in [(3.60,v,.183),(xa,v,.183),(xa,v-.15,.14),(xa,.57,.14),(3.90+.08*k,.48,.15)]]
    lines(name,[route],d,black,.018)
box('Dual-MPPT inverter housing',(3.19,2.455,1.53),(.61,.245,.67),d,black,bevel=.033)
box('Inverter face panel',(3.19,2.586,1.54),(.51,.029,.55),d,white,bevel=.012)
box('Inverter display',(3.19,2.603,1.60),(.23,.014,.085),d,black,bevel=.003)
for i in range(2):
    x=3.02+i*.33
    route=[(3.89+.09*i,2.44,2.16-.053*i),(3.82+.06*i,2.70,2.00-.055*i),(x+.10,2.70,1.95-.052*i),(x,2.65,1.865)]
    lines(f'MPPT {i+1} conduit',[route],d,black,.021)
    box(f'MPPT {i+1} entry',(x,2.496,1.85),(.095,.115,.075),d,black,bevel=.008)
# Indicators refer to the three repeatable pre-installation camera positions.
for i,x in enumerate((-2.42,0,2.42),1):
    v=2.68
    ring=[transform((x+.082*cos(radians(j)),v+.082*sin(radians(j)),.31)) for j in range(0,361,12)]
    lines(f'P{i} survey mark',[ring],survey,black,.010)
    text(f'P{i} label',f'P{i}',transform((x,v+.17,.31)),.13,survey,black,(theta,0,3.141592653589793))
survey.hide_render=True;survey.hide_viewport=True
camera(main,cam,'Roof overview',(-11,13,10.5),(0,.03,2.73),11.85)
roof_camera=main.camera
camera(main,cam,'Inverter and eave',(9,10,4.2),(3.20,2.22,1.72),2.35)
main.camera=roof_camera

setup(detail,1580,1230)
ds=group(detail,'Roof sheet and structural cut')
db=group(detail,'Flashing feet and rail profiles')
dp=group(detail,'Two modules and centre clamps')
dd=group(detail,'Alignment and rear cabling')
dc=group(detail,'Cameras')
box('Deck cutaway',(0,1.42,-.054),(3.06,2.85,.103),ds,white,cut,bevel=.009)
for j in (-1.05,0,1.05):
    box('Exposed support timber',(j,1.45,-.157),(.115,2.77,.175),ds,black,cut,bevel=.006)
box('Sheet atop deck',(0,1.42,.021),(3.06,2.85,.029),ds,white,cut,bevel=.004)
for j in (-1.38,-.92,-.46,0,.46,.92,1.38):
    box('Folded roof seam',(j,1.42,.052),(.047,2.84,.043),ds,black,cut,bevel=.004)
for v in (.88,1.95):
    for x in (-1.08,0,1.08):
        box('Isolation pad',(x,v,.096),(.19,.16,.027),db,black,cut,bevel=.005)
        box('Mount foot base',(x,v,.265),(.167,.139,.038),db,white,cut,bevel=.004)
        box('Mount foot upright',(x,v+.039,.329),(.137,.037,.131),db,white,cut,bevel=.004)
        lines('Projection — foot to roof',[[cut((x,v,h)),cut((x,v,h+.029))] for h in (.124,.178,.223)],dd,black,.0038)
    box('Mounting rail web',(0,v,.480),(2.80,.041,.103),db,white,cut,bevel=.005)
    box('Mounting rail base',(0,v,.426),(2.8,.105,.025),db,white,cut,bevel=.004)
    box('Mounting rail cap',(0,v,.541),(2.8,.094,.028),db,black,cut,bevel=.004)
    for x in (-1.21,0,1.21):
        box('Clamp plate',(x,v,.914),(.069,.103,.026),dp,white,cut,bevel=.005)
        box('Clamp screw shank',(x,v,.875),(.014,.014,.076),dp,black,cut,bevel=.002)
        lines('Projection — rail to clamp',[[cut((x,v,h)),cut((x,v,h+.027))] for h in (.578,.625,.672,.719,.766)],dd,black,.0038)
for x,tag in [(-.609,'Left'),(.609,'Right')]:
    module(tag+' module',x,1.415,.853,dp,cut)
    box(tag+' junction box',(x,2.10,.792),(.29,.22,.065),dd,black,cut,bevel=.012)
lines('DC connector pair',[[cut(p) for p in pts] for pts in [[(-.62,2.13,.75),(-.44,2.23,.72),(-.22,2.32,.70),(.12,2.33,.70),(.48,2.25,.73),(.62,2.13,.75)],[(-.62,2.13,.77),(-.45,2.24,.74),(-.21,2.38,.72),(.10,2.37,.72),(.49,2.26,.75),(.62,2.13,.77)]]],dd,black,.014)
camera(detail,dc,'Underframe close-up',(4.8,4.9,2.2),(.62,.25,.78),2.96)
camera(detail,dc,'Exploded mount detail',(-4.8,6.1,3.27),(0,.08,.86),4.38)

note=bpy.data.texts.new('WES scene notes')
note.write('WES A3A / local conceptual study\n\n01 Roof and PV Strings: 12 × 500 W, 2 strings of 6; 1.18 m × 1.90 m modules. Roof at 30 degrees, world +Y north. Optional survey collection shows P1–P3 before installation. The secondary camera isolates the eave and inverter.\n\n02 Mounting Cutaway: exploded assembly of the roof deck, roof sheet, feet, rails, modules, clamps and DC connectors. Exploded spacing, host roof outline, clearances, hardware and cable routes are schematic.\n')
bpy.context.window.scene=main
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type!='VIEW_3D': continue
        space=area.spaces.active
        space.overlay.show_overlays=False
        space.shading.light='STUDIO';space.shading.color_type='MATERIAL'
        space.shading.background_type='WORLD';space.shading.show_cavity=True
        space.shading.cavity_type='BOTH';space.shading.show_object_outline=True
        space.shading.show_specular_highlight=False
        space.region_3d.view_perspective='CAMERA'
        space.region_3d.view_camera_zoom=10
assert len([o for o in arr0.objects if o.name.endswith('/ frame')])==6
assert len([o for o in arr1.objects if o.name.endswith('/ frame')])==6
assert all(mat.diffuse_color[0] == mat.diffuse_color[1] == mat.diffuse_color[2] for mat in (black,white))
assert main.camera.name=='Roof overview' and detail.camera.name=='Exploded mount detail'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(DEST),compress=True)
