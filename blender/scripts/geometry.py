"""Shared parametric geometry for the Blender scene and technical projections (metres)."""
from dataclasses import dataclass
from math import cos, sin, tau, radians

@dataclass
class Part:
    name: str
    group: str
    vertices: tuple
    faces: tuple = ()
    weight: float = .36


def scene():
    items=[]
    def surface(name, group, vertices, weight=.34):
        items.append(Part(name,group,tuple(vertices),(tuple(range(len(vertices))),),weight))
    def line(name,g,points,w=.30):
        items.append(Part(name,g,tuple(points),(),w))
    def box(n,g,x,y,z,a,b,c,w=.39):
        vertices=tuple((x+xx*a,y+yy*b,z+zz*c) for zz in (0,1) for xx,yy in ((0,0),(1,0),(1,1),(0,1)))
        items.append(Part(n,g,vertices,((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)),w))
    def cyl(n,g,x,y,z,r,h,s=28):
        v=tuple((x+r*cos(tau*k/s),y+r*sin(tau*k/s),z+q*h) for q in (0,1) for k in range(s))
        faces=[tuple(reversed(range(s))),tuple(range(s,2*s))]
        faces += [(i,(i+1)%s,(i+1)%s+s,i+s) for i in range(s)]
        items.append(Part(n,g,v,tuple(faces),.32))
    def gable(name,g,x,y,a,b,eave,ridge,seams):
        mid=y+b/2
        box(name+' plinth',g,x-.14,y-.15,0,a+.28,b+.30,.20)
        box(name+' body',g,x,y,.20,a,b,eave-.20)
        for xx in (x,x+a):
            p=[(xx,y,eave),(xx,y+b,eave),(xx,mid,ridge)]
            surface(name+' gable',g,p if xx>x else p[::-1])
        rr=.20
        for h in (0,1):
            yy=y-rr if h==0 else y+b+rr
            zz=eave-(ridge-eave)*rr/(b/2)
            roof=[(x-rr,yy,zz),(x+a+rr,yy,zz),(x+a+rr,mid,ridge),(x-rr,mid,ridge)]
            surface(name+' roof',g,roof if h==0 else roof[::-1],.53)
            for k in range(seams):
                xx=x-rr+(a+2*rr)*k/(seams-1)
                line(name+' standing seam',g,((xx,yy,zz+.012),(xx,mid,ridge+.012)),.14)
            line(name+' gutter',g,((x-rr,yy,zz-.07),(x+a+rr,yy,zz-.07)),.50)
        line(name+' ridge',g,((x-rr,mid,ridge+.02),(x+a+rr,mid,ridge+.02)),.56)
    def window(n,g,x,y,z,w,h):
        for dz in (0,.07,h-.07,h):
            line(n,g,((x,y,z+dz),(x+w,y,z+dz)),.38)
        for xx in (x,x+.07,x+w/2,x+w-.07,x+w):
            line(n,g,((xx,y,z),(xx,y,z+h)),.38)
        line(n,g,((x,y,z+.52*h),(x+w,y,z+.52*h)),.30)
    def shutter(n,g,x,y,z,w,h):
        window(n,g,x,y,z,w,h)
        for step in range(1,13):
            zz=z+h*step/13;line(n+' lath',g,((x+.07,y,zz),(x+w-.07,y,zz)),.19)

    gable('Residence','House',2.7,6.0,10.7,9.2,3.20,5.86,27)
    for x,w,z,h in ((3.2,2.0,1.02,1.30),(5.9,1.2,.26,2.20),(8.0,2.2,1.02,1.30),(11.05,1.65,1.02,1.30)):
        window('Glazing and entry','House',x,5.987,z,w,h)
    box('Entrance step','House',5.78,5.33,.02,1.45,.67,.18)
    for x in (3.1,12.95):
        line('Rainwater downpipe','Water',[(x,5.80,3.12),(x,5.69,2.90),(x,5.69,.34)],.43)
    gable('Processing shed','Processing',22.1,6.3,8.3,8.0,3.45,5.03,20)
    for x in (22.76,26.54):shutter('Processing roller door','Processing',x,6.285,.24,2.86,2.62)
    gable('Service shed','Service',22.7,16.6,6.0,5.0,2.78,3.83,14)
    shutter('Service roller door','Service',23.2,16.585,.23,2.35,2.18)
    window('Service glazing','Service',26.25,16.584,1.1,1.3,.8)

    # Array sits on the north roof. The dimensions come from the candidate module envelope.
    pitch=radians(30); y0=10.80
    def roof_z(y):return 5.86-(y-10.60)*.57735
    for row in range(2):
        yy=y0+row*(1.90*cos(pitch)+.22)
        for rx in (.20,1.65):
            y=yy+rx*cos(pitch)
            line('Mounting rail','PV',[(4.18,y,roof_z(y)+.08),(11.90,y,roof_z(y)+.08)],.78)
        for i in range(6):
            x=4.30+i*1.25; module=f'{"A" if row==0 else "B"}{i+1:02d}'
            def pp(u,v,height=.115):
                yp=yy+1.90*v*cos(pitch);return(x+1.18*u,yp,roof_z(yp)+height)
            corners=((0,0),(0,1),(1,1),(1,0))
            surface(module+' module','PV',[pp(*p) for p in corners[::-1]],.63)
            for aa,bb in zip(corners,corners[1:]+corners[:1]):
                surface(module+' frame extrusion','PV',[pp(*aa,.09),pp(*bb,.09),pp(*bb),pp(*aa)],.36)
            line(module+' perimeter seal','PV',[pp(u,v,.119) for u,v in ((.035,.027),(.965,.027),(.965,.973),(.035,.973),(.035,.027))],.24)
            for j in range(1,6):
                u=.035+j*.93/6;line(module+' cell column','PV',[pp(u,.028,.121),pp(u,.972,.121)],.22)
            for k in range(1,12):
                v=.027+k*.946/12;line(module+' cell row','PV',[pp(.036,v,.121),pp(.964,v,.121)],.29 if k in (4,8) else .17)
            for j in range(6):
                u=.035+(j+.5)*.93/6;line(module+' busbar','PV',[pp(u,.028,.121),pp(u,.972,.121)],.09)
    box('Inverter wall cabinet','Electrical',13.44,8.25,1.12,.46,.94,.66)
    box('Main switchboard','Electrical',13.44,9.66,.98,.48,.84,1.03)
    box('Local controls','Electrical',13.44,10.80,1.31,.40,.52,.51)
    for z in (1.27,1.34,1.41,1.48,1.55):
        line('Inverter fins','Electrical',[(13.91,8.36,z),(13.91,8.99,z)],.24)
    for z in (1.80,1.52,1.24):
        for j in range(5):
            y=9.81+.115*j;box('Modular protective device','Electrical',13.91,y,z,.05,.079,.14,.24)
    box('Network pillar','Electrical',.87,6.86,.08,.54,.39,1.31)
    box('Protected branch junction','Electrical',21.70,7.38,.84,.42,.47,.72)
    box('Service saddle','Electrical',22.21,17.14,.87,.47,.38,.49)
    box('Optional storage clearance','Provision',14.18,10.50,.02,1.32,1.78,.20)
    for xy in ((15.35,6.58),(17.35,6.58)):
        xx,yy=xy;cyl('Rainwater cylinder','Water',xx,yy,.23,.88,2.15,32)
        for h in (.37,.61,.85,1.09,1.33,1.57,1.81,2.05,2.23):
            line('Tank stiffening ring','Water',[(xx+.888*cos(tau*k/48),yy+.888*sin(tau*k/48),h) for k in range(49)],.17)
        cyl('Tank lid','Water',xx,yy,2.38,.91,.09,32);cyl('Tank inlet','Water',xx+.28,yy,2.47,.14,.12,16)
    cyl('Heat-pump cylinder','Water',16.34,10.16,.21,.38,1.58,24)
    box('Heat-pump compressor','Water',16.00,9.80,1.79,.69,.71,.36)
    line('Fan grille outline','Water',[(16.34+.23*cos(tau*k/24),9.79,1.98+.15*sin(tau*k/24)) for k in range(25)],.31)
    for k in range(5):
        z=1.89+k*.037;line('Fan grille','Water',[(16.15,9.789,z),(16.52,9.789,z)],.2)
    box('Pressure pump enclosure','Water',18.52,7.52,.11,.78,.6,.54)
    for k in range(5):
        x=18.68+k*.09;line('Pump ventilation','Water',[(x,7.519,.25),(x,7.519,.52)],.2)
    for z in (.20,.30,.40,.50):
        line('Pad hatch','Foundation',[(14.15,5.58,z),(18.36,5.58,z)],.11)
    return items

# Routes are metres on the conceptual site datum. They share device and building geometry.
ROUTES={
 'dc': [((11.60,11.05,5.69),(13.75,11.05,5.69),(13.75,8.37,5.69),(13.75,8.37,1.70)),
        ((11.60,12.96,4.55),(13.95,12.96,4.55),(13.95,8.60,4.55),(13.95,8.60,1.68))],
 'ac': [((1.06,7.05,1.00),(1.06,7.05,-.36),(1.06,3.08,-.36),(13.85,3.08,-.36),(13.85,9.94,-.36),(13.85,9.94,1.31)),
        ((13.85,9.94,1.31),(13.85,8.7,1.31)),
        ((13.85,10.17,1.58),(13.06,10.17,1.58),(13.06,7.4,1.58),(8.0,7.4,1.58)),
        ((13.82,9.94,-.36),(13.82,4.41,-.36),(21.91,4.41,-.36),(21.91,7.53,-.36),(21.91,7.53,1.30),(23.8,7.53,1.30)),
        ((21.91,7.53,-.36),(21.91,15.41,-.36),(23.21,15.41,-.36),(23.21,17.27,-.36),(23.21,17.27,1.23)),
        ((13.86,10.05,.66),(15.70,10.05,.66),(16.02,10.05,.66),(16.02,10.05,1.63)),
        ((21.91,7.53,-.36),(20.13,7.53,-.36),(20.13,7.85,-.36),(19.00,7.85,-.36),(19.00,7.85,.31))],
 'water': [((12.95,5.69,2.90),(12.95,5.68,2.52),(15.64,5.68,2.52),(15.64,6.58,2.52)),
           ((15.35,6.58,.54),(15.35,7.74,.54),(17.35,7.74,.54),(17.35,6.58,.54)),
           ((17.35,7.74,.54),(18.76,7.74,.54),(18.76,8.30,.54),(18.76,8.30,-.62),(12.8,8.30,-.62),(12.8,8.30,.85),(10.04,8.30,.85)),
           ((16.34,10.16,1.18),(16.34,10.64,1.18),(16.34,10.64,.45),(13.1,10.64,.45),(12.52,10.64,.45))],
 'signal': [((13.81,11.08,1.57),(15.35,11.08,1.57),(15.35,8.75,1.57),(13.83,8.75,1.57)),
            ((13.82,10.95,1.52),(14.88,10.95,1.52),(14.88,9.49,1.52),(13.86,9.49,1.52)),
            ((13.81,11.14,1.55),(16.15,11.14,1.55),(16.15,10.15,1.55))],
 'reserve': [((13.85,10.15,1.06),(14.75,10.15,1.06),(14.75,11.42,1.06),(14.75,11.42,.22))],
}
