"""Vector orthographic projections, the physical service plan, and local cutaways."""
from pathlib import Path
import math
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.patches import Polygon, Circle, Rectangle, Arc, FancyArrowPatch
from geometry import scene, ROUTES

O=Path(sys.argv[1]); O.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.family':'serif','font.serif':['Times New Roman','STIXGeneral'],
 'pdf.fonttype':42, 'font.size':8, 'hatch.linewidth':.45})
PARTS=scene()
BLACK='#181818'; GREY='#666'; GUIDE='#a0a0a0'

def frame(v):
    w=np.array(v,dtype=float);w/=np.linalg.norm(w)
    ref=np.array([0,1.,0]) if abs(w[2])>.999 else np.array([0,0,1.])
    u=np.cross(ref,w);u/=np.linalg.norm(u); vv=np.cross(w,u)
    return np.vstack((u,vv,w)).T

def draw(ax,view,groups=None, offset=(0,0), routes=None, paint=True, weight=1., front_bias=False):
    matrix=frame(view); flat=[]
    route_lines=[]
    show_north_roof=view[2]>.5 and view[1]>=0
    for part in PARTS:
        if groups is not None and part.group not in groups: continue
        coords=np.asarray(part.vertices)@matrix
        coords[:,:2]+=offset
        if part.faces:
            for face in part.faces:
                shown=coords[list(face)];normal=np.cross(shown[1]-shown[0],shown[2]-shown[0]);
                if normal[2]<1e-6 and len(part.faces)>1: continue
                # Painter order for projected vector face plates. A roof wire remains above its own face.
                foremost=45 if show_north_roof and part.group=='PV' else 0
                lw=part.weight if 'cylinder' not in part.name.lower() or len(face)>4 else .085
                flat.append((foremost+float(np.mean(shown[:,2])),1,shown[:,:2],lw,part.group))
        else:
            for ij in range(len(coords)-1):
                shown=coords[ij:ij+2]
                if np.linalg.norm(shown[0,:2]-shown[1,:2])<.003: continue
                foremost=88 if show_north_roof and part.group=='PV' else 0
                if part.name.endswith('Mounting rail'): foremost=33 if show_north_roof else 0
                lw=part.weight*.66 if part.group=='PV' and any(k in part.name for k in ('cell','busbar')) else part.weight
                flat.append((foremost+float(np.mean(shown[:,2]))+.002,0,shown[:,:2],lw,part.group))
    for z, (dep,solid,xy,lw,g) in enumerate(sorted(flat,key=lambda f:f[0]),5):
        if solid:
            ax.add_patch(Polygon(xy,closed=True,facecolor='white' if paint else 'none',edgecolor=BLACK,lw=lw*weight,zorder=z));
        else:
            ax.plot(xy[:,0],xy[:,1],color=BLACK,lw=lw*weight,zorder=z,solid_capstyle='round')
    if routes:
        for k in routes:
            for raw in ROUTES[k]:
                xy=np.asarray(raw)@matrix;xy[:,:2]+=offset
                route_lines.append((k,xy[:,:2]))
        draw_routes(ax,route_lines,3000)
    return matrix

ROUTE_LOOK={'dc':(BLACK,1.02,'-'), 'ac':(BLACK,.70,'-'), 'water':(GREY,1.15,(0,(7,2))),
            'signal':(BLACK,.55,(0,(1,2.2))), 'reserve':(GREY,.57,(0,(5,2,1,2)))}

def draw_routes(ax,lines,level=3000):
    for key,points in lines:
        color,lw,ls=ROUTE_LOOK[key]; p=np.asarray(points)
        ax.plot(p[:,0],p[:,1],color='white',lw=lw+1.05,zorder=level,solid_joinstyle='round')
        ax.plot(p[:,0],p[:,1],color=color,lw=lw,ls=ls,zorder=level+1,solid_joinstyle='round')

def prim(ax,points,c=BLACK,lw=.55,ls='-',z=4000):
    p=np.asarray(points);ax.plot(p[:,0],p[:,1],c=c,lw=lw,ls=ls,zorder=z,solid_joinstyle='round')

def box(ax,x,y,w,h,fill='white',lw=.6,z=4030,hatch=None):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=fill,edgecolor=BLACK,lw=lw,zorder=z,hatch=hatch))

def circle(ax,x,y,r,fill='white',lw=.58,z=4030):
    ax.add_patch(Circle((x,y),r,facecolor=fill,edgecolor=BLACK,lw=lw,zorder=z))

def arrow(ax,a,b,c=BLACK,ms=7,z=4002):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=ms,lw=.64,color=c,zorder=z))

def canvas(ax,x,y):
    ax.set(xlim=x,ylim=y);ax.set_aspect('equal');ax.axis('off')

def label(ax,xy,s,**kwargs):
    ax.text(*xy,s,zorder=5000,ha='center',va='center',**kwargs)

def save(fig,name):
    fig.savefig(O/(name+'.pdf'),bbox_inches='tight',pad_inches=.025)
    plt.close(fig)

fig=plt.figure(figsize=(7.1,3.35))
ax=fig.add_axes([0,0,1,1]);canvas(ax,(-16.6,24.5),(-19.3,2.7));w=draw(ax,(.42,1.0,.75),weight=.98)
# Dashed datums are the only marks outside the shared mesh.
for v in [[(0,4,0),(32,4,0),(32,22.5,0)],[(0,4,0),(0,22.5,0),(32,22.5,0)]]:
    v2=np.asarray(v)@w;prim(ax,v2[:,:2],GUIDE,.50,(0,(6,3)),z=1)
# The crop is set by projected objects and datum corners to retain identical rigid geometry.
XYZ=np.asarray([v for p in PARTS for v in p.vertices]); xy=XYZ@w
ax.set_xlim(xy[:,0].min()-2,xy[:,0].max()+2);ax.set_ylim(xy[:,1].min()-1.4,xy[:,1].max()+1.8)
save(fig,'model_iso')

# Plan above a pair of equal-scale elevations. The dimensions are paper datums, not a site survey.
fig=plt.figure(figsize=(7.1,3.76))
plan=fig.add_axes([.012,.31,.60,.68]);front=fig.add_axes([.018,.02,.61,.255]);right=fig.add_axes([.648,.02,.33,.255]);
canvas(plan,(.3,31.3),(4.7,22.35));draw(plan,(0,0,1),weight=.95); label(plan,(1.9,21.3),'a',fontweight='bold',fontsize=10)
arrow(plan,(29.4,17.3),(29.4,21.1));label(plan,(29.4,21.67),'N',fontsize=7)
for xx in (2.7,13.4,22.1,30.4): prim(plan,[(xx,4.9),(xx,5.48)],GUIDE,.38)
canvas(front,(.0,32),(-.95,6.7));draw(front,(0,-1,0));prim(front,[(.0,0),(31.2,0)],BLACK,.55,z=1); label(front,(1.6,5.5),'b',fontweight='bold',fontsize=10)
canvas(right,(-22.0,-4),(-.95,6.7));draw(right,(1,0,0)); # Camera from east projects +y to the right.
right.set_xlim(4.0,22.0);prim(right,[(4.2,0),(21.8,0)],BLACK,.55,z=1);label(right,(5.2,5.5),'c',fontweight='bold',fontsize=10)
# A detail panel shares the same orthographic geometry as the model.
fu=fig.add_axes([.65,.37,.32,.55]); canvas(fu,(4.1,12.1),(10.5,14.75));draw(fu,(0,0,1),groups={'PV'},weight=1.20)
label(fu,(4.40,14.50),'d',fontweight='bold',fontsize=10)
prim(fu,[(4.30,10.64),(11.73,10.64)],BLACK,.40);prim(fu,[(4.30,10.59),(4.30,10.77)],BLACK,.4);prim(fu,[(11.73,10.59),(11.73,10.77)],BLACK,.4)
fig.text(.062,.983,'',fontsize=8)
save(fig,'model_views')

# Longitudinal study. Cabling, water and conduits run through the same equipment nodes as the plan.
fig=plt.figure(figsize=(7.05,4.42)); ax=fig.add_axes([.025,.035,.944,.92]);canvas(ax,(-.2,31.3),(-5.2,14.1));
mat=draw(ax,(0,-1,0),groups={'House','PV','Water','Electrical','Processing','Service','Provision'},weight=1.25)
prim(ax,[(.1,0),(31.0,0)],BLACK,.75,z=1)
prim(ax,[(.1,-1.12),(31.0,-1.12)],GUIDE,.4,(0,(3,3)),z=1)
for x in np.arange(.3,31,.22):prim(ax,[(x,-.13),(x-.09,-.26)],GUIDE,.33,z=1)
# Draw underground runs and the long projected gutter above roof-floor plane separately.
for k in ('dc','ac','water'):
    paths=[]
    for route in ROUTES[k]:
        if k=='dc' or min(p[2] for p in route)<0:
            v=np.array(route)@mat
            paths.append((k,v[:,:2]))
    draw_routes(ax,paths)
for u,v,key in [(5,-.36,'ac'),(15,-.36,'ac'),(17,-.62,'water')]:
    arrow(ax,(u-.65,v),(u,v),ROUTE_LOOK[key][0])
# Physical magnification boxes. The three leaders are references to the same hardware in elevation.
positions=[(5.55,10.7),(15.85,10.7),(25.65,10.7)]
spots=[(9.5,5.07),(13.8,1.71),(17.37,1.50)]
for p1,p2,mark in zip(positions,spots,('α','β','γ')):
    circle(ax,*p2,.44,fill='none',lw=.64);prim(ax,[p2,(p1[0],p1[1]-2.05)],GUIDE,.65,(0,(3,2)))
    box(ax,p1[0]-3.55,p1[1]-2.1,7.1,4.10,lw=.66,z=4050)
    box(ax,p1[0]-3.54,p1[1]+1.32,.68,.67,lw=.54,z=4051);label(ax,(p1[0]-3.21,p1[1]+1.66),mark,fontsize=8)
# α: panel frame, clamping point, rail and roof section.
x,y=positions[0]
for dx in np.arange(-2.55,2.6,.30):prim(ax,[(x+dx,y-1.20),(x+dx-.21,y-1.58)],GUIDE,.42,z=4060)
prim(ax,[(x-2.84,y-1.17),(x+2.84,y-1.17)],BLACK,.84,z=4060)
prim(ax,[(x-2.30,y-.86),(x-2.30,y-.38),(x-.22,y-.38),(x-.22,y-.78),(x+.22,y-.78),(x+.22,y-.38),(x+2.30,y-.38),(x+2.30,y-.86)],BLACK,.77,z=4060)
for xx in (-2.35,.33):
    box(ax,x+xx,y-.10,2.0,.17,lw=.78,z=4070);box(ax,x+xx,y+.075,2.0,.105,lw=.52,z=4070)
for xx in (-.46,.39):
    box(ax,x+xx-.12,y-.31,.24,.62,lw=.61,z=4080);circle(ax,x+xx,y+.39,.12,lw=.55,z=4080)
prim(ax,[(x-2.28,y+.69),(x+2.22,y+.69)],GUIDE,.51,(0,(2,2)),z=4060)
# β: DIN rail and wiring terminations.
x,y=positions[1];box(ax,x-2.58,y-1.31,5.15,2.55,lw=.68,z=4060)
for yy in (-.77,.09,.87):prim(ax,[(x-2.38,y+yy),(x+2.42,y+yy)],GUIDE,.41,z=4065)
for i in range(7):
    j=x-2.13+i*.59;box(ax,j,y-.26,.41,.93,lw=.60,z=4070)
    circle(ax,j+.20,y+.52,.076,lw=.50,z=4074);circle(ax,j+.20,y-.11,.076,lw=.50,z=4074)
    prim(ax,[(j+.20,y-.26),(j+.20,y-.89+i*.044),(x+2.22,y-.89+i*.044)],BLACK,.49,z=4072)
# γ: water level, inlet, bottom draw-off and pump chamber.
x,y=positions[2];box(ax,x-2.43,y-1.36,3.88,2.54,lw=.73,z=4060)
box(ax,x-2.40,y-1.32,3.82,1.39,fill='#ededed',lw=.27,z=4061,hatch='---')
prim(ax,[(x-1.8,y+1.54),(x-1.8,y+.68),(x-.97,y+.68)],BLACK,.73,z=4070)
prim(ax,[(x-.97,y-.99),(x-1.86,y-.99),(x-1.86,y-1.56),(x+2.66,y-1.56),(x+2.66,y-.73)],BLACK,.72,z=4070)
circle(ax,x+2.65,y-.43,.31,lw=.68,z=4070)
prim(ax,[(x+2.50,y-.56),(x+2.78,y-.26),(x+2.80,y-.55),(x+2.50,y-.56)],BLACK,.52,z=4072)
# Lower detail views: distinct conduit and water spaces, and the tank/heat-pump return.
for x,spot,letter in [(8.75,(10.77,-.4),'δ'),(22.55,(16.41,1.04),'ε')]:
    y=-3.68
    prim(ax,[spot,(x,y+1.4)],GUIDE,.61,(0,(3,2)),z=4020)
    box(ax,x-4.15,y-1.23,8.3,2.55,lw=.62,z=4060)
    box(ax,x-4.14,y+.65,.61,.66,lw=.55,z=4063)
    label(ax,(x-3.84,y+.97),letter,fontsize=7.4)
x=8.75;y=-3.68
poly=Polygon([(x-3.23,y+.58),(x-2.57,y-.88),(x+2.64,y-.88),(x+3.25,y+.58)],closed=True,facecolor='#efefef',edgecolor=GREY,lw=.5,hatch='...',zorder=4069);ax.add_patch(poly)
prim(ax,[(x-3.51,y+.59),(x+3.47,y+.59)],BLACK,.63,z=4070)
prim(ax,[(x-2.54,y+.12),(x+2.55,y+.12)],GREY,.45,(0,(4,3)),z=4075)
for xx,r in [(x-1.68,.34),(x-.77,.34),(x+.95,.29),(x+1.81,.29)]:
    circle(ax,xx,y-.35,r,lw=.58,z=4080);circle(ax,xx,y-.35,r*.63,fill='#eee',lw=.41,z=4081)
prim(ax,[(x+.05,y-.87),(x+.05,y+.50)],BLACK,.47,(0,(2.2,2.1)),z=4090)
x=22.55;y=-3.68
box(ax,x-.62,y-.83,1.24,1.55,lw=.65,z=4070)
box(ax,x-2.62,y-.34,.84,.64,lw=.65,z=4070)
prim(ax,[(x-1.80,y+.14),(x-.64,y+.14)],BLACK,.69,z=4075)
prim(ax,[(x-1.81,y-.21),(x-.92,y-.21),(x-.92,y-.45),(x-.61,y-.45)],BLACK,.69,z=4075)
prim(ax,[(x+.62,y+.42),(x+2.43,y+.42),(x+2.43,y-.41)],BLACK,.72,z=4075)
prim(ax,[(x+.62,y-.49),(x+1.82,y-.49),(x+1.82,y-.71),(x+2.88,y-.71)],GREY,.67,(0,(5,2)),z=4075)
for xx in [x+1.20,x+2.16]:
    prim(ax,[(xx-.14,y+.42-.13),(xx+.14,y+.42+.13),(xx+.14,y+.42-.13),(xx-.14,y+.42+.13),(xx-.14,y+.42-.13)],BLACK,.49,z=4080)
for yy in (-.50,-.37,-.22,-.06,.10,.25,.40):
    prim(ax,[(x-.46,y+yy),(x+.46,y+yy+.09)],GUIDE,.45,z=4080)
save(fig,'system_elevation')

# Top-view CAD plate. The crossing gaps are explicit in the traces, with junctions only at endpoints.
fig=plt.figure(figsize=(7.05,4.71)); ax=fig.add_axes([.02,.03,.97,.94]);canvas(ax,(-.2,32.1),(1.7,23.2));
mat=draw(ax,(0,0,1),routes=ROUTES,weight=1.33)
for x,y in [(13.85,9.94),(21.91,7.53),(17.35,7.74),(1.06,7.05),(16.34,10.16)]: circle(ax,x,y,.104,BLACK,.43)
for start,end,key in [((6.5,3.08),(7.8,3.08),'ac'),((17.1,4.41),(18.2,4.41),'ac'),((14.7,8.30),(13.5,8.30),'water'),((21.91,11.08),(21.91,12.48),'ac'),((13.75,10.55),(13.75,9.47),'dc')]:
    arrow(ax,start,end,ROUTE_LOOK[key][0]);
for x in (2.3,8.0,13.75,19.7,25.4,30.6):
    prim(ax,[(x,2.14),(x,2.49)],GUIDE,.42)
for y in (5.55,10.7,15.4,21.4):prim(ax,[(.24,y),(.77,y)],GUIDE,.42)
prim(ax,[(.38,2.32),(31.32,2.32)],GUIDE,.42);prim(ax,[(.48,2.32),(.48,22.55)],GUIDE,.42);
arrow(ax,(30.65,19.55),(30.65,21.53),BLACK);label(ax,(30.65,22.03),'N',fontsize=8.3)
# Representative electrical terminal and non-electrical components, integrated in the physical plan.
for x,y in [(13.72,8.65),(21.91,7.53),(23.21,17.27)]:
    box(ax,x-.18,y-.15,.36,.30,lw=.59);prim(ax,[(x-.10,y-.06),(x+.10,y+.09)],BLACK,.54,z=4040)
for r in ((15.70,10.05),(19.00,7.85)):
    circle(ax,*r,.17,lw=.55);prim(ax,[(r[0]-.11,r[1]),(r[0]+.11,r[1])],BLACK,.51,z=4050)
# Enlarged panel/inverter and local signal interfaces form a non-geographic callout.
box(ax,2.1,16.61,10.45,4.92,fill='white',lw=.64,z=4075)
prim(ax,[(12.55,18.35),(14.20,17.30),(13.92,10.80)],GUIDE,.55,(0,(3,2)),z=4072)
for i in range(6):
    tx=2.74+.66*i
    for yy in (18.14,19.43):
        box(ax,tx,yy,.47,.56,lw=.47,z=4080)
        prim(ax,[(tx+.235,yy),(tx+.235,yy+.56)],GUIDE,.29,z=4082)
for yy in (18.42,19.71):
    prim(ax,[(2.67,yy),(7.18,yy),(7.18,19.09),(7.74,19.09)],BLACK,.66,z=4079)
box(ax,7.75,18.51,1.24,1.23,lw=.74,z=4080)
prim(ax,[(7.88,18.66),(8.84,19.52)],BLACK,.51,z=4081)
box(ax,10.00,18.57,1.73,1.12,lw=.63,z=4080)
prim(ax,[(8.99,19.12),(10.00,19.12)],BLACK,.71,z=4084)
for xx in (10.27,10.64,11.01,11.38):
    box(ax,xx,18.79,.22,.64,lw=.44,z=4084)
box(ax,10.48,17.07,.78,.55,lw=.54,z=4080)
prim(ax,[(10.88,18.56),(10.88,17.62)],BLACK,.51,(0,(1,1.6)),z=4084)
save(fig,'system_plan')

# Four grey dispatch states. Same physical terminals in every tile, shaded by equipment role.
fig,axs=plt.subplots(1,4,figsize=(7.30,1.78),layout='constrained')
# Defined dispatch examples, assuming residential demand and enabled priority controls.
for ax, (label0, solar, heat, grid) in zip(axs,[('a  Early morning',False,False,True),('b  Solar window',True,True,False),('c  Late afternoon',True,False,True),('d  Overnight',False,False,True)]):
    canvas(ax,(0,9.6),(0,8.6));ax.set_title(label0,loc='left',fontsize=8.4,fontweight='bold',pad=2)
    # The houses and plant are icons here to convey when circuits are available.
    box(ax,.82,5.96,2.2,1.46,fill='#ddd' if solar else 'white',hatch='///' if solar else None)
    for s in [1.56,2.30]:prim(ax,[(s,5.96),(s,7.42)],lw=.41,z=4035)
    prim(ax,[(.82,6.68),(3.02,6.68)],lw=.41,z=4035)
    box(ax,.82,3.40,2.2,1.42,fill='#ddd' if grid else 'white');prim(ax,[(1.31,4.07),(2.49,4.07)],lw=.67,z=4040)
    box(ax,4.09,4.75,1.2,1.45,lw=.79);circle(ax,4.69,5.46,.26,lw=.56,z=4035)
    box(ax,6.72,5.94,2.14,1.46,fill='#ddd',lw=.67);prim(ax,[(6.72,7.4),(7.78,7.95),(8.86,7.4)],lw=.67)
    box(ax,7.29,2.86,.98,1.52,fill='#ddd' if heat else 'white');
    ax.add_patch(Arc((7.78,4.37),.97,.45,theta1=0,theta2=180,edgecolor=BLACK,lw=.60,zorder=4040))
    for yy in (3.41,3.62):prim(ax,[(7.31,yy),(8.24,yy)],lw=.43,z=4040)
    prim(ax,[(2.51,6.02),(2.51,5.71),(4.07,5.71)],BLACK if solar else GUIDE,.85,'-' if solar else '--');
    prim(ax,[(3.0,4.07),(3.71,4.07),(3.71,5.19),(4.08,5.19)],BLACK if grid else GUIDE,.85,'-' if grid else '--');
    prim(ax,[(5.29,5.59),(6.48,5.59),(6.48,6.94),(6.72,6.94)],BLACK,.78);
    prim(ax,[(5.29,4.97),(6.04,4.97),(6.04,3.62),(7.29,3.62)],BLACK if heat else GUIDE,.78,'-' if heat else '--');
    for i,tx in enumerate(('PV','Grid','Service','DHW')):
        label(ax,[(1.93,7.82),(1.93,3.07),(7.78,8.28),(7.78,2.42)][i],tx,fontsize=7.0)
    prim(ax,[(.87,1.70),(8.86,1.70)],GUIDE,.53,z=4000)
    circle(ax,{'a  Early morning':2.5,'b  Solar window':4.5,'c  Late afternoon':6.7,'d  Overnight':8.0}[label0],1.70,.15,BLACK,.38)
    label(ax,(1.12,1.14),'06',fontsize=6.8);label(ax,(8.60,1.14),'24',fontsize=6.8)
save(fig,'dispatch_states')
