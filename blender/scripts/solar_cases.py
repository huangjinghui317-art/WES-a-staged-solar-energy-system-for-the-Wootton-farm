from math import sin,cos,exp,asin,atan2,radians,degrees
import json
from pathlib import Path
PHI=radians(-32.32)
def angle_delta(a,c):
    return (a-c+180)%360-180
def horizon(a):
    return 3+26*exp(-(angle_delta(a,0)/23)**2)+14.5*exp(-(angle_delta(a,82)/13)**2)+11.5*exp(-(angle_delta(a,-86)/11)**2)
def sun(t):
    h=radians(15*(t-12))
    direction=(-sin(h),-sin(PHI)*cos(h),cos(PHI)*cos(h))
    return direction,degrees(atan2(direction[0],direction[1])),degrees(asin(direction[2]))
def frame(t):
    direction,az,el=sun(t);limit=horizon(az)
    return {'hour':t,'direction':direction,'az':az,'el':el,'horizon':limit,'beam':'Below horizon' if el<=0 else ('Blocked' if el<=limit else 'Visible')}
T=[(5.5,'Predawn',.069,0,'Low light'),(6.75,'Early morning',.25,.86,'Backlight check'),
   (9,'Morning',.57,1.95,'Daylight candidate'),(12,'Solar noon',.77,2.85,'Glare check'),
   (15,'Afternoon',.53,1.80,'Daylight candidate'),(17.25,'Late afternoon',.19,.73,'Backlight check'),
   (18.5,'Dusk',.053,0,'Low light'),(21,'Night',.004,0,'Reuse model')]
CASE=[]
for j,(t,name,sky,direct,cv) in enumerate(T,1):
    h,m=int(t),round((t-int(t))*60)
    CASE.append(dict(frame(t),id=j,time=f'{h:02d}:{m:02d}',name=name,sky=sky,direct=direct,cv=cv))
if __name__=='__main__':
    grid=[frame(i/60) for i in range(1441)]
    hz=[[a/2,horizon(a/2)] for a in range(-360,361)]
    (Path(__file__).resolve().parent.parent/'daylight_scenarios.json').write_text(json.dumps({'cases':CASE,'day':grid,'horizon':hz}))
    for d in CASE: print(d['time'],round(d['az'],2),round(d['el'],2),round(d['horizon'],2),d['beam'])
