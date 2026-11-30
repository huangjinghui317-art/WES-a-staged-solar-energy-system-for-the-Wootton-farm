"""Publication figures from the WES workbook and fixed infrared test outputs."""
from pathlib import Path
import csv
import json
import sys
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import Polygon, FancyArrowPatch, Rectangle, Circle
from matplotlib.ticker import MaxNLocator, PercentFormatter
from sklearn.metrics import roc_curve, precision_recall_curve
from scipy.ndimage import gaussian_filter, sobel
import openpyxl

P=Path(__file__).resolve().parent
O=Path(sys.argv[2]) if len(sys.argv)>2 else P/'out'/'figures'; O.mkdir(exist_ok=True,parents=True)
book=openpyxl.load_workbook(sys.argv[1],read_only=True,data_only=True)
M=json.loads((P/'metrics.json').read_text())
X=json.loads((P/'examples.json').read_text())
E=json.loads((P/'extra_metrics.json').read_text())
with (P/'held_out_predictions.csv').open() as f: rows=list(csv.DictReader(f))
with (P/'baseline_binary_test.csv').open() as f: base_rows=list(csv.DictReader(f))
assert [r['sample_id'] for r in rows]==[r['sample_id'] for r in base_rows]
COL=V,Y,G,R='#58449B','#A6A4A8','#343438','#8270AC'
INK='#202020'; GR='#6b6b6b'; RULE='#e1e1e1'; B='black'
plt.rcParams.update({'font.family':'serif','font.serif':['Times New Roman','STIXGeneral','DejaVu Serif'],
 'mathtext.fontset':'stix','font.size':8,'axes.labelsize':8,'xtick.labelsize':7.5,'ytick.labelsize':7.5,
 'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.5,'xtick.major.width':.5,
 'ytick.major.width':.5,'xtick.major.size':2.5,'ytick.major.size':2.5,'pdf.fonttype':42,
 'savefig.dpi':300, 'legend.fontsize':7.3,'legend.frameon':False,'axes.unicode_minus':False})
def save(fig,name):
 fig.savefig(O/(name+'.pdf'),bbox_inches='tight',pad_inches=.035)
 plt.close(fig)
def panel(ax,s):
 ax.set_title(s,loc='left',fontsize=9,fontweight='bold',pad=5)
def grid(ax,axis='y'):
 ax.set_axisbelow(True); ax.grid(axis=axis,color=RULE,linewidth=.45)
def key(ax,ncol=2,loc='best'):
 ax.legend(loc=loc,ncol=ncol,handlelength=1.55,columnspacing=.8,borderaxespad=.35,labelspacing=.25)
def data(sheet,first,last):
 return list(book[sheet].iter_rows(min_row=first,max_row=last,values_only=True))

# Monthly energy partitions, grid dependence, and PV fraction.
mon=data('A2 monthly',5,16); month=[a[0] for a in mon]; i=np.arange(12)
raw,load,pv,b,c,adj=np.array([r[1:] for r in mon],float).T
selfuse=load-b; export=pv-selfuse
fig,axs=plt.subplots(1,3,figsize=(6.72,2.38),layout='constrained')
a,d,j=axs
for ax in axs: ax.set_xticks(i[::2],month[::2]); grid(ax)
panel(a,'a  Service demand'); a.plot(i,raw,color=R,marker='.',label='Before retrofit');a.plot(i,load,color=V,ls='--',marker='s',ms=2.4,label='After retrofit');a.fill_between(i,load,raw,color=R,alpha=.10);a.set(ylabel='kWh/month',ylim=(300,1510));key(a,1,'upper right')
panel(d,'b  Option B PV use');d.bar(i,selfuse,color=G,label='Direct'); d.bar(i,export,bottom=selfuse,color=Y,label='Export',hatch='///',edgecolor=INK,linewidth=.22);d.set(ylabel='kWh/month',ylim=(0,1170));key(d,2,'upper right')
panel(j,'c  Grid purchases by option');j.plot(i,load,color=R,marker='.',label='A · grid');j.plot(i,adj,color=V,ls='--',marker='s',ms=2.4,label='B · PV');j.plot(i,c+26.28/12,color=G,ls='-.',marker='^',ms=2.6,label='C · storage');j.set(ylabel='kWh/month',ylim=(0,1510));key(j,1,'upper right')
save(fig,'energy')

# Actual crops plus class-specific Grad-CAM. Rasterise tiles only; labels stay vector.
heatmap=LinearSegmentedColormap.from_list('ir',[(0.,'#091349'),(.18,'#1644b6'),(.37,'#02a4ef'),(.52,'#18e1d0'),(.66,'#ddeb43'),(.81,'#ffce25'),(.91,'#f97420'),(1.,'#bb211a')])
def field_and_base(cam,raw,w=240,h=144):
 smooth=np.asarray(Image.fromarray(cam.astype('float32')).resize((w,h),Image.Resampling.BILINEAR)).clip(0,1)
 base=np.asarray(Image.fromarray(raw.astype('float32')).resize((w,h),Image.Resampling.BILINEAR))
 return smooth,base
def composite(cam,raw):
 alpha=(.72*cam**.82)[...,None]
 return raw[...,None]*(1-alpha)+heatmap(cam)[...,:3]*alpha

fig=plt.figure(figsize=(6.85,2.78)); top=.847; l=.096; widths=.143; step=.15; h=.207
labels=['Nominal','Single hot cell','Diode pattern','Offline module','Shading','Missed hot cell']
for n,(e,title) in enumerate(zip(X,labels)):
 x=l+n*step
 fig.text(x+widths/2,.986,f'{chr(97+n)}  {title}',ha='center',fontsize=8.3,fontweight='bold')
 fig.text(x+widths/2,.935,f"{e['prediction']} {e['confidence']:.0%}",ha='center',color=INK if e['target']==e['prediction'] else V,fontsize=7.8)
 fig.text(x+widths/2,.889,f"#{e['id']}",ha='center',color=GR,fontsize=7.2)
 raw=np.rot90(np.asarray(e['image'],dtype=np.uint8)); lo,hi=np.percentile(raw,[2,98]); raw=np.clip((raw-lo)/max(hi-lo,1),0,1)
 cam=np.rot90(np.asarray(e['heat'])); smooth,base=field_and_base(cam,raw)
 for k in range(3):
  ax=fig.add_axes([x,top-h-k*(h+.020),widths,h]);ax.set_axis_off()
  if k==0:
   ax.imshow(raw,cmap='gray',vmin=0,vmax=1,interpolation='nearest',aspect='auto')
   continue
  ax.imshow(composite(smooth,base),interpolation='nearest',aspect='auto')
  if k==2:
   shape=gaussian_filter(base,sigma=6.)
   gradient=np.hypot(sobel(shape,axis=0),sobel(shape,axis=1))
   inner=gradient[6:-6,6:-6]; cut=np.quantile(inner,.87)
   # Only thermal edges near positive model evidence are drawn. This is a display layer.
   masked=np.ma.masked_where(smooth<.16,gradient)
   if not masked.mask.all() and masked.min()<cut<masked.max():
    ax.contour(masked,levels=[cut],colors=['#f5f5f5'],linewidths=.43,linestyles='--')
   if smooth.min()<.70<smooth.max():
    ax.contour(smooth,levels=[.70],colors=['#171717'],linewidths=.49)
for k,hdr in enumerate(('IR crop','Composite','Edge detail')): fig.text(.085,top-h/2-k*(h+.020),hdr,ha='right',va='center',fontweight='bold',fontsize=7.8)
ax=fig.add_axes([.197,.090,.33,.038]);ax.imshow(np.linspace(0,1,500)[None,:],cmap=heatmap,aspect='auto');ax.set_axis_off()
fig.text(.181,.108,'0',ha='right',va='center');fig.text(.538,.108,'1',va='center');fig.text(.578,.108,'Relative positive evidence',va='center',fontsize=8)
save(fig,'evidence_overlays')

# Main results. Source labels retain their original granularity.
y=np.array([r['expected_group']!='Nominal' for r in rows]); p=np.array([float(r['p_anomaly']) for r in rows]); pb=np.array([float(r['baseline_anomaly_score']) for r in base_rows]);
fig=plt.figure(figsize=(6.83,3.43),layout='constrained'); gs=fig.add_gridspec(1,3,width_ratios=(1.06,1,1.30))
left=gs[0].subgridspec(2,1,height_ratios=(1.04,.94));a=fig.add_subplot(left[0]);e=fig.add_subplot(left[1]);d=fig.add_subplot(gs[1]);k=fig.add_subplot(gs[2]);
panel(a,'a  Five-group confusion'); cm=np.asarray(M['cnn']['matrix']); rel=cm/cm.sum(1)[:,None]; names=['Nominal','Hot cell','Diode','Offline','Other'];
colors=np.empty((5,5,3));
for i in range(5):
 for j0 in range(5):
  intensity=.06+.88*rel[i,j0]; colors[i,j0]=(1-intensity)+intensity*np.array(to_rgb(G if i==j0 else R))
a.imshow(colors,aspect='auto'); a.set_xticks(range(5),['N','H','D','O','X']); a.set_yticks(range(5),names);a.set_xlabel('Predicted group');a.tick_params(length=0);[sp.set_visible(False) for sp in a.spines.values()]
for i in range(5):
 for j0 in range(5):a.text(j0,i,f'{cm[i,j0]}',ha='center',va='center',color='white' if rel[i,j0]>.65 else INK,fontweight='bold' if i==j0 else 'normal',fontsize=7.2)
panel(e,'b  Per-group performance'); grid(e,'x')
for metric,marker,shade,delta in [('precision','s',G,-.11),('recall','o',V,.11)]:
 vals=[M['cnn']['per_class'][name][metric] for name in names]
 e.scatter(vals,np.arange(5)+delta,marker=marker,label=metric.capitalize(),s=11,color=shade,zorder=3)
e.set_yticks(range(5),names);e.set_ylim(5.72,-.60);e.set(xlim=(.45,1.02),xticks=[.5,.75,1]);key(e,2,'lower right')
grid(d,'both');d.set(xlim=(0,1),ylim=(0,1.025),xticks=[0,.5,1],yticks=[0,.5,1]);
panel(d,'c  ROC');
for scores,color,name,which in [(p,V,'CNN','cnn'),(pb,Y,'Linear','baseline')]:
 fpr,tpr,_=roc_curve(y,scores);d.plot(fpr,tpr,color=color,lw=1.1,ls='-' if which=='cnn' else '--',label=f'{name} {M[which]["auc"]:.3f}')
s=M['screen'];d.scatter(1-s['specificity'],s['sensitivity'],s=17,marker='D',color=R,zorder=3); d.plot([0,1],[0,1],color=GR,lw=.6,ls=':');
d.set(xlabel='False-positive rate',ylabel='Sensitivity');key(d,1,'lower right');
panel(k,'d  Review rates by label'); groups=M['subgroups']; n=np.array([g['n'] for g in groups]); rate=np.array([g['flag_rate'] for g in groups]); z=1.96; den=1+z*z/n; med=(rate+z*z/(2*n))/den; half=z*np.sqrt(rate*(1-rate)/n+z*z/(4*n*n))/den
tag=['Nominal','Cell','Multi-cell','Hot spot','Multi hot spot','Diode','Multi-diode','Offline','Cracking','Shading','Soiling','Vegetation']; k.set_yticks(range(12),[f'{a} ({b})' for a,b in zip(tag,n)],fontsize=7.0);k.invert_yaxis();k.set(xlim=(0,1.035),ylim=(11.6,-.6),xlabel='Flagged fraction',xticks=[0,.25,.5,.75,1]);grid(k,'x')
for idx,g in enumerate(groups):
 c={'Nominal':R,'Diode':Y,'Hot cell':V,'Offline':G,'Other':G}[g['group']]; k.errorbar(rate[idx],idx,xerr=[[max(0,rate[idx]-(med[idx]-half[idx]))],[max(0,(med[idx]+half[idx])-rate[idx])]],color=c,fmt=['s','o','D','^','v'][M['classes'].index(g['group'])],ms=3,lw=.8,capsize=1.8)
save(fig,'diagnostics')

# Threshold behaviour, calibration and controlled deletion by category.
with (P/'ablation_test.csv').open() as f: ab=list(csv.DictReader(f))
fig,axs=plt.subplots(1,3,figsize=(6.73,2.40),layout='constrained'); a,d,j=axs
for ax in axs: grid(ax)
t=np.linspace(.05,.95,91);sens=np.array([(p[y]>=v).mean() for v in t]);spec=np.array([(p[~y]<v).mean() for v in t]);
panel(a,'a  Threshold sensitivity');a.plot(t,sens,color=V,label='Sensitivity');a.plot(t,spec,color=G,label='Specificity'); a.plot(t,(sens+spec)/2,color=R,ls='--',label='Balanced accuracy'); a.axvline(.58,color=INK,lw=.7,ls=':');a.set(xlabel='Anomaly score threshold',ylabel='Rate',ylim=(.35,1.07));key(a,1,'lower center');
panel(d,'b  Reliability on the test split');d.plot([0,1],[0,1],color=GR,ls=':',lw=.7);
for score,c,which in [(p,V,'cnn'),(pb,Y,'baseline')]:
 xx=[];yy=[];nn=[]
 for ii in range(10):
  z=(score>=ii/10)&(score<(ii+1)/10 if ii<9 else score<=1)
  if z.any(): xx.append(score[z].mean()); yy.append(y[z].mean()); nn.append(z.sum())
 d.plot(xx,yy,color=c,lw=.7,ls='-' if which=='cnn' else '--',label=f'{which.upper()}  Brier {E[which]["brier"]:.3f}'); d.scatter(xx,yy,s=np.array(nn)**.52*.73,color=c,zorder=3)
d.set(xlim=(0,1),ylim=(0,1.04),xlabel='Mean score',ylabel='Abnormal fraction');key(d,1,'lower right')
panel(j,'c  Confidence after image ablation');
for name,col,marker in zip(['Hot cell','Diode','Offline','Other'],COL,['o','s','D','^']):
 m=E['ablation_correct_positive'][name]['med_drop']; idx=[10,20,30]
 selected=[r for r in ab if int(r['expected'])==int(r['predicted'])==M['classes'].index(name) and int(r['positive_cam'])]
 for mode,values,style in [('high',m[::2],'-'),('low',m[1::2],'--')]:
  quantiles=np.quantile([[float(r[mode+str(area)]) for area in idx] for r in selected],[.25,.75],axis=0)
  j.fill_between(idx,quantiles[0],quantiles[1],color=col,alpha=.095 if mode=='low' else .16,linewidth=0)
  j.plot(idx,values,color=col,marker=marker if mode=='high' else '.',ms=2.8,lw=.95,ls=style,label=name if mode=='high' else None)
j.set(xticks=[10,20,30],xlabel='Crop area replaced (%)',ylabel='Median score drop');key(j,2,'upper left')
save(fig,'ablation')
# Financial decomposition, two climate trajectories and discounted expenditure over time.
annual=data('Annual',5,34); summary=data('Summary',5,25)
fig,axs=plt.subplots(1,3,figsize=(6.76,2.50),layout='constrained'); a,d,j=axs;
for ax in axs: grid(ax)
cap=np.array(summary[0][1:4],float); rr=np.arange(3); opts=['A · Grid','B · PV','C · Battery'];
pv_import=np.array([sum(row[7]*row[10] for row in annual if row[0]==option) for option in 'ABC']); pv_credit=np.array([sum(row[8]*row[10] for row in annual if row[0]==option) for option in 'ABC']); pv_lcc=np.array(summary[8][1:4],float); fixed=pv_lcc-cap-pv_import+pv_credit
panel(a,'a  Present cost' );
for vals,c,name in [(cap,V,'Capital'),(pv_import,Y,'Imports'),(fixed,GR,'Supply + O&M')]:
 i0={'Capital':0,'Imports':cap,'Supply + O&M':cap+pv_import}[name]; a.bar(rr,vals/1000,bottom=np.array(i0)/1000,color=c,width=.56,hatch={'Capital':'','Imports':'///','Supply + O&M':'..'}[name],edgecolor=INK,linewidth=.25,label=name)
a.bar(rr,-pv_credit/1000,width=.56,color=G,label='Export credit');a.scatter(rr,pv_lcc/1000,marker='D',s=16,color=R,label='Net LCC',zorder=4);a.set_xticks(rr,opts);a.set(ylabel='AUD thousands',ylim=(-6,93));key(a,2,'upper left')
panel(d,'b  Climate inventory');
for idx,(c,lbl) in enumerate([(Y,'Constant grid'),(G,'Declining grid')]):
 x0=rr+(.36*idx-.18)
 equipment=np.array(summary[11][1:4],float); total=np.array((summary[12] if idx==0 else summary[13])[1:4],float)
 d.bar(x0,equipment,width=.30,color=V,label='Equipment' if idx==0 else None);d.bar(x0,total-equipment,bottom=equipment,width=.30,color=c,hatch='//' if idx==0 else '..',edgecolor=INK,linewidth=.22,label=lbl)
d.set_xticks(rr,opts);d.set(ylabel=r't CO$_2$e',ylim=(0,124));key(d,1,'upper left')
panel(j,'c  Cumulative cost');
for idx,(opt,c,m,ls) in enumerate(zip('ABC',[R,V,G],['o','s','^'],[':','-','--'])):
 flow=[row[11] for row in annual if row[0]==opt]; j.plot(range(11),(cap[idx]+np.r_[0,np.cumsum(flow)])/1000,color=c,marker=m,ms=2.4,ls=ls,label=opt)
j.set(xlabel='Year',ylabel='AUD thousands',ylim=(17,55),xticks=[0,2,4,6,8,10]);key(j,3,'lower right')
save(fig,'appraisal')
# Static engineering drawing. Roof plan, camera projection, and module-local coordinates.
def line(ax,a,b,lw=.55,ls='-',c=INK): ax.plot([a[0],b[0]],[a[1],b[1]],lw=lw,ls=ls,color=c)
def label(ax,x,y,s,size=7,**kw): ax.text(x,y,s,fontsize=size,color=INK,**kw)
def frame(ax,points,hatch=None,fill=False,**kw): ax.add_patch(Polygon(points,closed=True,fill=fill,hatch=hatch,edgecolor=INK,lw=.64,**kw))
def dim(ax,a,b,s,offset=(0,.16)):
 ax.add_patch(FancyArrowPatch(a,b,arrowstyle='<->',mutation_scale=6,lw=.5,color=INK));label(ax,(a[0]+b[0])/2+offset[0],(a[1]+b[1])/2+offset[1],s,6.6,ha='center')
def blank(ax,name,x,y): ax.set(xlim=x,ylim=y); ax.axis('off'); panel(ax,name)
fig,axs=plt.subplots(4,figsize=(3.27,4.86),layout='constrained',gridspec_kw={'height_ratios':[.96,.85,1,.51]});a,d,j,q=axs
blank(a,'a  Roof-plane register',(-.3,10.4),(-.4,5.1));a.add_patch(Rectangle((.18,.28),8.25,3.75,fill=False,edgecolor=INK,lw=.7));
for yy in [1.02,2.42]:
 for idx in range(6):
  x=.69+1.23*idx; active=yy>2 and idx==3
  a.add_patch(Rectangle((x,yy),.99,1.24,facecolor='#dedede' if active else 'white',edgecolor=INK,lw=.64,hatch='///' if active else None));label(a,x+.495,yy+.60,f'{"A" if yy>2 else "B"}{idx+1:02d}',6.3,ha='center',va='center',backgroundcolor='white')
for py in (.6,3.87): line(a,(.65,py),(8.74,py),.5,'--')
for py,tag0 in ((.60,'MPPT 2'),(3.87,'MPPT 1')): label(a,8.78,py,tag0,6.2,va='center')
line(a,(.69,4.00),(.69,4.60),.4);line(a,(7.83,4.00),(7.83,4.60),.4); dim(a,(.69,4.53),(7.83,4.53),'7.08 m active, before gaps');a.annotate('N',(9.65,3.68),(9.65,2.55),ha='center',fontsize=7,arrowprops={'arrowstyle':'-|>','lw':.6});
label(a,.19,-.16,'Plan view; two strings of six. Hatched module = A04.',6.6)
blank(d,'b  Three-dimensional capture geometry',(-.2,10.2),(-.13,4.35)); poly=np.array([[1.02,.64],[6.4,.44],[8.76,1.94],[3,2.49]]);frame(d,poly,fill=True,facecolor='#f4f4f4')
for t1 in np.linspace(0,1,7):line(d,poly[0]*(1-t1)+poly[1]*t1,poly[3]*(1-t1)+poly[2]*t1,.42)
line(d,(2.01,1.56),(7.58,1.20),.43); cam=(4.85,3.68); d.add_patch(Rectangle((4.35,3.55),1,.42,fill=False,edgecolor=INK,lw=.65));label(d,5.58,3.74,'LWIR camera',7,va='center');
for t1 in (3/6,4/6):
 for t2 in (.5,1):
  pos=(poly[0]*(1-t1)+poly[1]*t1)*(1-t2)+(poly[3]*(1-t1)+poly[2]*t1)*t2;line(d,cam,pos,.48,'--')
label(d,7.12,2.92,'Corner rays',6.5);label(d,.21,.13,'Raking view: reflective/glare areas can imitate anomalies.',6.6)
blank(j,'c  Four-point projective crop',(-.12,10.05),(-.23,4.4));
quad=np.array([[.43,.63],[4.05,.48],[3.74,3.50],[.95,3.80]]); frame(j,quad); flat=np.array([[6.62,.60],[9.55,.60],[9.55,3.78],[6.62,3.78]]);frame(j,flat)
unit=np.array([[0,0],[1,0],[1,1],[0,1]])
def projective(coords):
 equations=[]; values=[]
 for (u,v),(x,y) in zip(unit,coords):
  equations.extend([[u,v,1,0,0,0,-u*x,-v*x],[0,0,0,u,v,1,-u*y,-v*y]]);values.extend((x,y))
 h=np.r_[np.linalg.solve(equations,values),1.].reshape(3,3)
 def project(u,v):
  r=h@np.array([u,v,1]); return r[:2]/r[2]
 return project
for coords in (quad,flat):
 project=projective(coords)
 for v in np.linspace(0,1,7)[1:-1]: line(j,project(v,0),project(v,1),.36)
 for v in np.linspace(0,1,11)[1:-1]: line(j,project(0,v),project(1,v),.36)
 for idx,(x,y) in enumerate(coords,1): j.plot(x,y,marker='o',ms=2.6,color=INK);label(j,x+(-.27 if idx in (1,4) else .20),y,str(idx),6.4,ha='center',va='center')
label(j,5.34,2.42,r'$\mathbf{x}\prime\sim H\mathbf{x}$',8,ha='center');label(j,5.34,1.75,'4 matched',6.5,ha='center');label(j,5.34,1.40,'corners',6.5,ha='center');label(j,8.08,.16,'40 × 24 pixels',6.6,ha='center');
blank(q,'d  Idealised thermal signatures',(-.12,10.3),(-.3,1.85));
for idx,tag0 in enumerate(['Local cell','Substring band','Module-wide']):
 x0=.42+3.25*idx; w0=2.74; h0=1.1; 
 q.add_patch(Rectangle((x0,.32),w0,h0,fill=False,edgecolor=INK,lw=.57))
 for k0 in np.linspace(.0,1,7)[1:-1]: line(q,(x0+w0*k0,.32),(x0+w0*k0,1.42),.35)
 for k0 in (.25,.5,.75): line(q,(x0,.32+h0*k0),(x0+w0,.32+h0*k0),.35)
 if idx==0: q.add_patch(Rectangle((x0+w0*3/6,.32+h0/2),w0/6,h0/4,edgecolor=INK,facecolor='#cacaca',hatch='///',lw=.55))
 if idx==1: q.add_patch(Rectangle((x0+w0*2/6,.32),w0/3,h0,edgecolor=INK,facecolor='none',hatch='xxx',lw=.55))
 if idx==2: q.add_patch(Rectangle((x0,.32),w0,h0,edgecolor=INK,facecolor='none',hatch='..',lw=.55))
 label(q,x0+w0/2,-.11,tag0,6.7,ha='center')
save(fig,'survey_detail')

# Static machine-vision detail. Exact feature scales and a receptive-field cutaway.
fig,axs=plt.subplots(2,figsize=(3.25,2.7),layout='constrained'); a,d=axs
blank(a,'a  Spatial scales and output channels',(-.16,11),(-.35,3.35));
for idx,(hh,ww,cc,dims) in enumerate([(40,24,1,'40 × 24'),(20,12,12,'20 × 12'),(20,12,24,'20 × 12'),(10,6,24,'10 × 6'),(10,6,40,'10 × 6')]):
 x=.30+2.14*idx;xx=.72+.012*ww; yy=.65+.026*hh; y= .33
 for slide in reversed(range(1+int(cc>1)+int(cc>20))):
  a.add_patch(Rectangle((x+.11*slide,y+.09*slide),xx,yy,facecolor='white',edgecolor=INK,lw=.53))
 for q in np.linspace(0,1,min(ww,6)+1)[1:-1]:line(a,(x+q*xx,y),(x+q*xx,y+yy),.30)
 for q in np.linspace(0,1,min(hh,10)+1)[1:-1]:line(a,(x,y+q*yy),(x+xx,y+q*yy),.3)
 label(a,x+.48,2.80,['IR crop','Block 1','Block 2','Block 3','Block 4'][idx],6.8,ha='center');label(a,x+.48,2.31,f'{cc} ch.',6.8,ha='center');label(a,x+.48,-.09,dims,6.8,ha='center')
blank(d,'b  Final-cell support and Grad-CAM',(-.07,11),(-.25,4.05));
for x0,ww,hh,col0 in [(0,4,3,'#eee'),(6.2,4,3,'white')]:
 d.add_patch(Rectangle((x0,.45),ww,hh,facecolor=col0,edgecolor=INK,lw=.63));
 for idx in range(1,10):line(d,(x0+ww*idx/10,.45),(x0+ww*idx/10,3.45),.34)
 for idx in range(1,6):line(d,(x0,.45+hh*idx/6),(x0+ww,.45+hh*idx/6),.34)
d.add_patch(Rectangle((.55,.78),2.20,2.75,facecolor='none',hatch='////',edgecolor=INK,lw=.66));d.add_patch(Rectangle((7.8,1.45),.4,.5,facecolor=INK,edgecolor=INK,lw=.45));label(d,2,.04,'22 × 22 px input support',6.8,ha='center');label(d,8.2,.04,'10 × 6 feature map',6.8,ha='center');line(d,(2.75,3.53),(8.17,1.94),.51,'--');line(d,(2.75,.78),(8.17,1.45),.51,'--');
save(fig,'cnn_detail')

# Corley Fig. 7 as a real farm-scale reference, with annotations independently distinguishable.
# A second 6 × 3 grid compares class evidence and anomaly evidence on identical crops.
screen=json.loads((P/'screen_cases.json').read_text())
fig=plt.figure(figsize=(6.85,2.75));n=6;l=.105;widths=.144;step=.1475;top=.838;hh=.21
for i,e in enumerate(screen):
 x=l+i*step
 fig.text(x+widths/2,.973,f'{chr(97+i)}  {e["title"]}',ha='center',fontsize=8.1,fontweight='bold')
 fig.text(x+widths/2,.912,f'#{e["id"]} · score {e["score"]:.2f}',ha='center',fontsize=7.6)
 pixels=np.rot90(np.asarray(e['image'],dtype=np.uint8));lo,hi=np.percentile(pixels,[2,98]);gray=np.clip((pixels-lo)/max(1,hi-lo),0,1)
 gray=np.asarray(Image.fromarray(gray.astype('float32')).resize((240,144),Image.Resampling.NEAREST))
 for k,item in enumerate(('gray','class_cam','screen_cam')):
  ax=fig.add_axes([x,top-hh-k*(hh+.021),widths,hh]);ax.set_axis_off()
  if k==0:
   ax.imshow(pixels,cmap='gray',vmin=lo,vmax=max(lo+1,hi),interpolation='nearest',aspect='auto')
   continue
  layer=np.rot90(np.asarray(e[item],dtype='float32'));sm=np.asarray(Image.fromarray(layer).resize((240,144),Image.Resampling.BILINEAR)).clip(0,1);
  ax.imshow(composite(sm,gray),interpolation='nearest',aspect='auto')
for k,s in enumerate(('IR crop','Class overlay','Screen overlay')):fig.text(.096,top-hh/2-k*(hh+.021),s,ha='right',va='center',fontweight='bold',fontsize=7.7)
fig.text(.113,.108,'Colour opacity: relative positive evidence',va='center',fontsize=8)
fig.text(.987,.108,'Validation-selected screen threshold: 0.58',ha='right',va='center',fontsize=8)
save(fig,'screen_cases')
