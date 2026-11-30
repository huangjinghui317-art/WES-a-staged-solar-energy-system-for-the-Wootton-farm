"""Dress the measured-envelope Option B model as a rural concept scene."""
from pathlib import Path
from math import sin, cos, tau, sqrt, radians, exp
from random import Random
import sys
import bpy
from mathutils import Vector

folder=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:]
source=folder.parent/'WES_A3A_Detailed_Concept.blend'
output=Path(args[0])
bpy.ops.wm.open_mainfile(filepath=str(source))
sc=bpy.context.scene
rng=Random(458)

def collection(name):
    c=bpy.data.collections.new(name);sc.collection.children.link(c);return c
site=collection('Site | terrain and access')
architecture=collection('Site | building and plant detail')
landscape=collection('Site | trees and understory')
photos=collection('Capture cameras | three report views')
lighting=collection('Daylight | world and sun')

def move(obj,col):
    for old in tuple(obj.users_collection): old.objects.unlink(obj)
    col.objects.link(obj)

def material(name,c,rough=.56,metal=0.,base_noise=None,wave=None):
    m=bpy.data.materials.new(name);m.diffuse_color=(*c,1)
    m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links
    bs=n.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*c,1);bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
    pos=n.new('ShaderNodeNewGeometry')
    if base_noise:
        scale,low,hi,strength,distance=base_noise
        noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=scale;noise.inputs['Detail'].default_value=4.;noise.inputs['Roughness'].default_value=.73
        l.new(pos.outputs['Position'],noise.inputs['Vector'])
        ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.24;ramp.color_ramp.elements[0].color=(*low,1);ramp.color_ramp.elements[1].position=.84;ramp.color_ramp.elements[1].color=(*hi,1)
        l.new(noise.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs['Color'],bs.inputs['Base Color'])
        if strength:
            bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=strength;bump.inputs['Distance'].default_value=distance;l.new(noise.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs['Normal'],bs.inputs['Normal'])
    if wave:
        axis,frequency,detail,distance=wave
        node=n.new('ShaderNodeTexWave');node.wave_type='BANDS';node.bands_direction=axis;node.inputs['Scale'].default_value=frequency;node.inputs['Distortion'].default_value=detail;l.new(pos.outputs['Position'],node.inputs['Vector'])
        bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.33;bump.inputs['Distance'].default_value=distance;l.new(node.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs['Normal'],bs.inputs['Normal'])
    return m

cream=material('Warm-grey painted weatherboard',(.58,.54,.44),.69,base_noise=(3.4,(.35,.33,.28),(.64,.59,.47),.10,.015),wave=('Z',1.55,.03,.021))
steel=material('Galvanised roof standing seam',(.30,.34,.35),.38,.57,base_noise=(7.2,(.21,.24,.25),(.42,.45,.44),.17,.016),wave=('X',2.3,.0,.012))
shedroof=material('Workshop corrugated galvalume',(.34,.38,.37),.39,.61,base_noise=(6.,(.25,.28,.28),(.49,.49,.45),.11,.012),wave=('X',2.5,.02,.011))
olive=material('Workshop ribbed cladding',(.32,.36,.27),.58,.20,base_noise=(4.,(.25,.30,.24),(.46,.45,.34),.10,.012),wave=('X',2.85,.02,.024))
sage=material('Storage shed painted sheet',(.31,.34,.33),.57,.20,wave=('X',2.7,.02,.024))
charcoal=material('Powder-coated graphite',(.054,.064,.067),.40,.24)
zinc=material('Brushed aluminium and rails',(.42,.45,.45),.34,.66)
concrete=material('Broom-finished footing',(.41,.39,.35),.8,base_noise=(14.,(.24,.235,.214),(.51,.49,.445),.47,.022))
pv=material('Blue-black mono-PERC and coated glass',(.018,.047,.087),.225,.28,base_noise=(78.,(.010,.026,.058),(.035,.082,.136),.10,.002))
bs=pv.node_tree.nodes.get('Principled BSDF');bs.inputs['Coat Weight'].default_value=.30;bs.inputs['Coat Roughness'].default_value=.22
bus=material('Fine photovoltaic ribbons',(.13,.19,.23),.40,.52)
poly=material('Ribbed dark olive water tank',(.116,.158,.102),.48,base_noise=(8.,(.075,.098,.062),(.148,.185,.114),.13,.015))
pipe=material('Rainwater and pressure pipes',(.28,.29,.245),.47,.25)
metal=material('Electrical steel cabinet',(.62,.64,.60),.44,.29)
glass=material('Tinted blue-grey glazing',(.046,.091,.115),.19,.42);glass.node_tree.nodes.get('Principled BSDF').inputs['Coat Weight'].default_value=.34
wood=material('Oiled timber',(.24,.135,.064),.67,base_noise=(4.,(.15,.081,.033),(.31,.191,.096),.22,.025),wave=('Z',1.1,.14,.011))
rust=material('Weathered roller doors',(.40,.41,.35),.54,.28,wave=('Z',2.3,.0,.016))

for o in list(sc.objects):
    if not o.users_collection or o.type not in {'MESH','CURVE'}: continue
    group=o.users_collection[0].name;n=o.name.lower();m=charcoal
    if group=='House':
        m=steel if any(k in n for k in ('roof','standing seam','gutter','ridge')) else cream
        if 'plinth' in n or 'step' in n:m=concrete
        if 'glazing' in n:m=charcoal
    elif group in ('Processing','Service'):
        m=shedroof if any(k in n for k in ('roof','standing seam','gutter','ridge')) else (olive if group=='Processing' else sage)
        if 'plinth' in n:m=concrete
        if 'roller' in n or 'glazing' in n:m=charcoal
    elif group=='PV':
        m=pv if n.endswith(' module') else (bus if any(k in n for k in ('cell','busbar')) else zinc)
        if 'perimeter seal' in n:m=charcoal
        if o.type=='CURVE':o.data.bevel_depth=.003 if 'cell' in n or 'busbar' in n else o.data.bevel_depth
    elif group=='Water':
        m=poly if any(k in n for k in ('rainwater cylinder','tank lid','tank stiffening')) else (metal if 'heat-pump' in n else pipe)
        if 'grille' in n:m=charcoal
    elif group=='Electrical':m=metal if not any(k in n for k in ('fins','protective')) else charcoal
    elif group=='Foundation' or group=='Provision':m=concrete
    if group in ('DC','AC','Signal','Standby','Hydraulic'):
        o.hide_render=True;o.hide_set(True)
    o.data.materials.clear();o.data.materials.append(m)
    if o.type=='MESH' and n.endswith(' roof'):
        mod=o.modifiers.new('Standing-seam steel thickness','SOLIDIFY');mod.thickness=.064

def cube(name,at,dim,mat,col=architecture,bevel=.025):
    bpy.ops.mesh.primitive_cube_add(size=1,location=at);o=bpy.context.object;o.name=name;move(o,col)
    o.dimensions=dim
    if bevel:
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        v=o.modifiers.new('Edge relief','BEVEL');v.width=bevel;v.segments=2
        n=o.modifiers.new('Normals','WEIGHTED_NORMAL');n.keep_sharp=True
    o.data.materials.append(mat);return o

def line(name,points,width,mat,col=architecture):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.bevel_depth=width;c.bevel_resolution=1
    s=c.splines.new('POLY');s.points.add(len(points)-1)
    for p,v in zip(s.points,points):p.co=(*v,1)
    o=bpy.data.objects.new(name,c);col.objects.link(o);c.materials.append(mat);return o

def mesh(name,verts,faces,materials,col):
    m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.update()
    o=bpy.data.objects.new(name,m);col.objects.link(o)
    for mat in materials:m.materials.append(mat)
    return o

# Real openings, trims and surface details sit proud of the structural model.
for side in (6.0,15.2):
    sg=-1 if side==6. else 1
    for x,w,z,h in [(4.20,2.,1.68,1.30),(9.10,2.20,1.68,1.30),(11.87,1.65,1.68,1.30)]:
        cube('Residence | recessed glass',(x,side+sg*.018,z),(w-.11,.07,h-.12),glass,bevel=.008)
        cube('Residence | sill',(x,side+sg*.054,z-h/2-.020),(w+.12,.16,.065),zinc,bevel=.011)
        for xx in (x-w/2,x,x+w/2):cube('Window vertical trim',(xx,side+sg*.061,z),(.052,.047,h),charcoal,bevel=.005)
        for zz in (z-h/2,z,z+h/2):cube('Window horizontal trim',(x,side+sg*.061,zz),(w,.047,.052),charcoal,bevel=.005)
    cube('Residence | timber entry',(6.50,side+sg*.027,1.33),(1.19,.085,2.14),wood)
    cube('Residence | entry sidelight',(6.20,side+sg*.079,1.66),(.27,.022,1.16),glass,bevel=.005)
    cube('Residence | door handle',(6.85,side+sg*.093,1.14),(.13,.065,.045),zinc,bevel=.008)
    cube('Residence | threshold',(6.50,side+sg*.26,.14),(1.60,.53,.21),concrete)
    for z in (.24,.38,2.75,2.90):
        cube('Residence | horizontal casing',(8.04,side+sg*.024,z),(10.68,.045,.041),cream,bevel=.005)
    cube('Residence | eave fascia',(8.05,side+sg*.18,3.10),(11.0,.11,.14),charcoal,bevel=.010)
for cx,y,w,h in [(24.19,6.30,2.86,2.61),(27.97,6.30,2.86,2.61),(24.37,16.60,2.35,2.17)]:
    cube('Workshop | corrugated roller shutter',(cx,y-.037,.23+h/2),(w,.09,h),rust,bevel=.008)
    for i in range(1,int(h/.115)):
        z=.23+i*.115;cube('Roller shutter profile',(cx,y-.091,z),(w-.10,.029,.021),sage,bevel=.005)
    for xx in (cx-w/2,cx+w/2):cube('Shutter jamb',(xx,y-.091,.23+h/2),(.072,.10,h),charcoal,bevel=.007)
    cube('Workshop slab apron',(cx,y-1.11,.03),(w+.60,2.23,.09),concrete)
for x,y,z in [(13.94,8.70,1.54),(13.94,9.99,1.75),(13.85,11.05,1.59)]:
    cube('Cabinet gasket',(x,y,z),(.049,.49,.31),charcoal,bevel=.019)
    cube('Sealed status viewport',(x+.026,y,z+.034),(.016,.29,.098),glass,bevel=.011)
    line('Exterior conduit',((x-.1,y,z-.22),(x-.12,y,.45),(x-.19,y+.31,.19)),.034,charcoal)
cube('Tank equipment pad',(16.43,6.69,.054),(5.24,2.66,.15),concrete)
cube('Heat pump pad',(16.42,10.15,.054),(1.37,1.42,.15),concrete)
for x in (15.35,17.35):
    line('Tank | exposed rainwater riser',((x,5.49,.20),(x,5.49,2.56),(x+.29,5.49,2.66),(x+.29,6.30,2.66),(x+.29,6.30,2.55)),.065,pipe)
    line('Tank | valved outlet',((x,5.71,.66),(x,5.31,.66),(x+.85,5.31,.66)),.045,pipe)
for x in (22.,30.48,28.78):
    y=6.18 if x<30.5 and x!=28.78 else 16.48
    line('Roof drainage downpipe',((x,y,3.06),(x,y-.14,2.80),(x,y-.14,.32)),.046,zinc)

# North workshop elevations receive recessed ventilation and a personnel entry.
for x,y,z,w in ((24.25,14.3,2.63,1.22),(27.85,14.3,2.63,1.22),(25.25,21.6,2.01,1.14)):
    cube('Shed | louvred vent surround',(x,y+.062,z),(w,.095,.56),charcoal,bevel=.014)
    for i in range(5):cube('Rear ventilation louvre',(x,y+.117,z-.20+i*.10),(w-.08,.055,.050),zinc,bevel=.003)
cube('Rear personnel door',(29.06,14.34,1.35),(1.05,.10,2.14),rust)
cube('Rear door pull',(28.69,14.408,1.14),(.095,.071,.035),zinc,bevel=.010)

# Terrain: flat building bench, gently rising paddocks and rolling tree line.
grass=material('Paddock | mottled pasture',(.185,.249,.085),.85,base_noise=(.79,(.076,.119,.031),(.28,.334,.13),.42,.072))
dirt=material('Drive | crushed sandy gravel',(.31,.28,.21),.82,base_noise=(22.,(.15,.133,.096),(.47,.41,.291),.51,.044))
road=material('Outer track | worn compacted earth',(.24,.210,.155),.86,base_noise=(29.,(.121,.107,.071),(.34,.301,.227),.50,.026))

def height(x,y):
    margin=max(0, max(2-x,x-32,4-y,y-25))
    blend=1-exp(-margin/11)
    return -.085+blend*(.62*sin(x*.085+y*.076)+.44*sin(y*.157-x*.038)+.15*cos(x*.357+y*.219))

x0,y0=-90,-85; nx,ny=124,118;sx,sy=1.55,1.55
verts=[(x0+i*sx,y0+j*sy,height(x0+i*sx,y0+j*sy)) for j in range(ny) for i in range(nx)]
faces=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)]
o=mesh('Rolling terrain | survey-independent landscape',verts,faces,[grass],site)
for f in o.data.polygons:f.use_smooth=True

def track(name,pts,mat):
    v=[];f=[]; n=len(pts)
    for i,(x,y,w) in enumerate(pts):
        before=pts[max(0,i-1)];after=pts[min(n-1,i+1)];dx,dy=after[0]-before[0],after[1]-before[1];a=sqrt(dx*dx+dy*dy)
        for sign in (-1,1):
            d=w*(.51+.035*sin(i*1.31+sign*2.4));xx=x+sign*dy/a*d;yy=y-sign*dx/a*d;v.append((xx,yy,height(xx,yy)+.05))
        if i:f.append((2*i-2,2*i-1,2*i+1,2*i))
    return mesh(name,v,f,[mat],site)

track('Access drive | graded loop',[(x,3.7+.44*sin(x*.124)+.019*x,4.55-.33*cos(x*.31)) for x in range(-38,37)],dirt)
track('Shed road | north branch',[(31.7+.36*sin(y*.18),y,3.28+.36*sin(y*.13)) for y in range(4,28)],dirt)
track('Residence footpath',[(6.50,3.80,1.21),(6.50,4.45,1.24),(6.50,5.1,1.19),(6.50,5.95,1.23)],concrete)
track('House service path',[(14.75,4.5,1.16),(14.72,7.0,1.18),(14.71,9.3,1.12),(14.68,11.6,1.19)],concrete)
for offset in (-1.19,1.13): track('Worn wheel lane',[(x,3.7+.44*sin(x*.124)+.019*x+offset,.59+.09*sin(x*.42)) for x in range(-38,37)],road)

# Fence and gate, built as surveyed-context scenery with no electrical role.
fence=material('Weathered hardwood fence posts',(.186,.128,.083),.78,base_noise=(6.2,(.109,.076,.047),(.30,.20,.12),.24,.015))
wire=material('Galvanised fence strands',(.33,.36,.34),.48,.59)
for y,xrange in [(29.4,range(-46,62,3)),(-1.8,range(-46,7,3)),(-1.8,range(13,62,3))]:
    xs=list(xrange)
    for x in xs:cube('Paddock fence post',(x,y,height(x,y)+.60),(.13,.12,1.35),fence,site,.012)
    for lev in (.31,.56,.81,1.07):line('Paddock fence strand',[(x,y,height(x,y)+lev) for x in xs],.009,wire,site)
for z in (.36,.58,.81,1.04):line('Farm gate rails',[(7.1,-1.8,z),(12.8,-1.8,z)],.034,zinc,site)
for x in (7.1,12.8):line('Farm gate uprights',[(x,-1.8,.33),(x,-1.8,1.08)],.033,zinc,site)
line('Farm gate diagonal',[(7.1,-1.8,.37),(12.8,-1.8,1.04)],.024,zinc,site)

# Fine grass leaves. A single low-weight mesh contains field and verge tufts.
tufts=[material('Grass blade %d'%i,c,.87) for i,c in enumerate(((.16,.233,.065),(.237,.308,.078),(.32,.33,.111),(.092,.155,.044)))]
v=[];f=[];ind=[]
for _ in range(17000):
    x=rng.uniform(-47,74);y=rng.uniform(-28,53)
    if (2.4<x<13.8 and 5.55<y<15.6) or (21.8<x<30.7 and 5.96<y<14.6) or (22.4<x<29.3 and 16.2<y<22.) or (14<x<19.3 and 5.2<y<11.):continue
    if abs(y-(3.7+.44*sin(x*.124)+.019*x))<2.52 and x<37:continue
    if 29.7<x<33.8 and 4<y<28:continue
    h=rng.uniform(.048,.22);z=height(x,y)+.04;pix=rng.randrange(4)
    for j in range(3):
        theta=rng.uniform(0,tau);w=rng.uniform(.011,.022);dx,dy=cos(theta)*w,sin(theta)*w
        a=len(v);v.extend([(x-dx,y-dy,z),(x+dx,y+dy,z),(x+dy*3.2,y-dx*3.2,z+h*rng.uniform(.72,1.15))]);f.append((a,a+1,a+2));ind.append(pix)
o=mesh('Pasture | grass blades and roadside tufts',v,f,tufts,site)
for face,i in zip(o.data.polygons,ind):face.material_index=i

# Tapered woody branches with foliage cards; wing angles and clump shapes vary by seed.
bark=material('Eucalypt pale peeling bark',(.27,.247,.180),.81,base_noise=(7.,(.16,.126,.088),(.45,.405,.304),.40,.04))
leafs=[material('Eucalypt leaf canopy %d'%i,c,.68) for i,c in enumerate(((.123,.189,.078),(.199,.27,.102),(.095,.162,.075),(.267,.334,.133),(.153,.248,.118)))]

def tree(x,y,h,seed):
    r=Random(seed);z=height(x,y); sway=r.uniform(-.39,.40); root=Vector((x,y,z)); tv=[];tf=[]; lv=[];lf=[];ln=[]
    def branch(pts,widths):
        begin=len(tv); ring=6
        for s,(p,rad) in enumerate(zip(pts,widths)):
            axis=(pts[min(s+1,len(pts)-1)]-pts[max(0,s-1)]).normalized();u=axis.cross(Vector((0,1,0))).normalized();v=axis.cross(u).normalized()
            for j in range(ring):tv.append(p+rad*(cos(tau*j/ring)*u+sin(tau*j/ring)*v))
            if s:
                a=begin+ring*(s-1)
                tf.extend((a+j,a+(j+1)%ring,a+(j+1)%ring+ring,a+j+ring) for j in range(ring))
    branch([root,root+Vector((sway,0,h*.42)),root+Vector((sway*.55,.15,h*.74)),root+Vector((sway*1.6,.28,h*.95))],[h*.032,h*.024,h*.016,h*.008])
    for j in range(9):
        th=tau*j/9+r.uniform(-.36,.36);L=h*r.uniform(.146,.285); radial=Vector((cos(th),sin(th),0));p=root+Vector((sway,0,h*(.43+.045*j)))
        mid=p+radial*L*.62+Vector((0,0,h*.102));top=p+radial*L+Vector((0,0,h*r.uniform(.205,.322)))
        branch([p,mid,top],[h*.014,h*.009,h*.0036])
        for q in range(3):
            th2=th+r.uniform(-1.15,1.15);dire=Vector((cos(th2),sin(th2),r.uniform(.18,.76))).normalized();tip=top+dire*h*r.uniform(.096,.184)
            branch([mid.lerp(top,.74),top,tip],[h*.005,h*.003,.010])
            radius=h*r.uniform(.105,.195)
            for k in range(85):
                while True:
                    u0=r.uniform(-1,1);v0=r.uniform(-1,1);w0=r.uniform(-1,1)
                    if u0*u0+v0*v0+w0*w0<1:break
                center=tip+Vector((u0*radius,v0*radius,w0*radius*.76));dl=h*r.uniform(.008,.022);dw=dl*r.uniform(.31,.58);a=r.uniform(0,tau);b=r.uniform(-.85,.85)
                u=Vector((cos(a),sin(a),b)).normalized()*dl;v=Vector((-sin(a),cos(a),r.uniform(-.65,.65))).normalized()*dw
                idx=len(lv);lv.extend([center-u,center+v,center+u,center-v]);lf.append((idx,idx+1,idx+2,idx+3));ln.append(r.randrange(len(leafs)))
    trunk=mesh('Eucalypt | taper and limbs',tv,tf,[bark],landscape)
    for p in trunk.data.polygons:p.use_smooth=True
    crown=mesh('Eucalypt | textured canopy',lv,lf,leafs,landscape)
    for p,ix in zip(crown.data.polygons,ln):p.material_index=ix

for j in range(36):
    x=-38+j*2.55+rng.uniform(-1.5,1.5);y=-17+rng.uniform(-11.5,2.75)
    tree(x,y,rng.uniform(6.2,12.7),170+j)
for j in range(22):
    x=rng.uniform(-37,66);y=rng.uniform(32.5,52.1)
    tree(x,y,rng.uniform(6.1,12.1),280+j)
for j,(x,y,h) in enumerate([(-2,18,7.0),(33,20.1,6.2),(34,24,7.5),(-6,8,8.0),(37,5,7.9),(-5,29,7.3)]):tree(x,y,h,360+j)

# Camera names match the screenshot slots in Appendix E.
def camera(name,location,target,lens):
    d=bpy.data.cameras.new(name);d.lens=lens;d.sensor_width=36;d.clip_end=420
    o=bpy.data.objects.new(name,d);photos.objects.link(o);o.location=location;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
sc.camera=camera('01 Site overview',(45.1,36.4,25.4),(16.3,11.2,1.45),35)
camera('02 Array and inverter',(20.5,24.0,12.2),(9.4,11.4,3.1),38)
camera('03 Service yard',(32.5,-13.0,10.8),(17.0,7.9,1.47),35)
world=bpy.data.worlds.new('Rural daylight');world.use_nodes=True
n=world.node_tree.nodes;bg=n.get('Background')
bg.inputs['Strength'].default_value=.42
bg.inputs['Color'].default_value=(.34,.45,.62,1)
sc.world=world
sun=bpy.data.lights.new('Diffuse afternoon sun','SUN');sun.energy=2.9;sun.angle=radians(3.1);sun.color=(1.,.927,.81)
o=bpy.data.objects.new('Diffuse afternoon sun',sun);lighting.objects.link(o);o.rotation_euler=Vector((.49,-.54,-.88)).to_track_quat('-Z','Y').to_euler()
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=44
sc.cycles.use_denoising=True;sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=3;sc.cycles.glossy_bounces=3
sc.render.resolution_x=1920;sc.render.resolution_y=1080;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.view_settings.view_transform='AgX';sc.view_settings.exposure=0.2
sc['report_scene']='Option B landscape concept assembled from the engineering model. Terrain, vegetation and appearance are illustrative.'
sc['capture_images']='01: site-overview.png | 02: pv-detail.png | 03: service-yard.png'
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            sp=a.spaces.active;sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=10
            sp.overlay.show_overlays=False;sp.shading.type='SOLID';sp.shading.color_type='MATERIAL';sp.shading.show_cavity=True;sp.shading.show_shadows=True
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
print('SCENE_READY',len(bpy.data.objects),len(bpy.data.cameras),sc.camera.name)
if len(args)>1:
    sc.render.resolution_percentage=42;sc.cycles.samples=12
    for i,camera_name in enumerate(('01 Site overview','02 Array and inverter','03 Service yard'),1):
        sc.camera=bpy.data.objects[camera_name]; sc.render.filepath=str(Path(args[1]).with_name(f'farm_camera_{i:02d}.png')); bpy.ops.render.render(write_still=True)
