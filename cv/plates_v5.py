"""Draw the eight unlabelled Grad-CAM crops, legend and two project-plan plates."""
import csv
import json
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import openpyxl

P=Path(__file__).resolve().parent
workbook=Path(sys.argv[1]); output=Path(sys.argv[2]); output.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.family':'serif','font.serif':['Times New Roman','STIXGeneral','DejaVu Serif'],
                     'font.size':8.8,'pdf.fonttype':42,'axes.linewidth':.52,
                     'axes.spines.top':False,'axes.spines.right':False})
first=json.loads((P/'examples.json').read_text())
cases={row['id']: row for row in json.loads((P/'screen_cases.json').read_text())}
with (P/'held_out_predictions.csv').open() as f:
    held={row['sample_id']:row for row in csv.DictReader(f)}
ids=['17136','5176','1700','218','2908','4937','13100','201']
byid={row['id']: row['heat'] for row in first}
for key in ('13100','201'):
    assert cases[key]['prediction']==held[key]['cnn_group']
    byid[key]=cases[key]['class_cam']
cmap=LinearSegmentedColormap.from_list('positive evidence',[(0.,'#09113f'),(.20,'#1836a4'),(.40,'#02a8e7'),(.55,'#20dccd'),(.71,'#f7e339'),(.87,'#f68c1e'),(1.,'#b62019')])
# The complete canvas is 20:9. Only a–h appear on the figure.
fig=plt.figure(figsize=(7.0,3.15),facecolor='white')
width=.226; tile_height=width*(20/9)*(24/40)
for i,key in enumerate(ids):
    x=.010+(i%4)*.235; y=.535-(i//4)*.485
    ax=fig.add_axes([x,y,width,.407]); field=np.asarray(byid[key],dtype=float)
    assert field.shape==(40,24)
    ax.imshow(np.rot90(field),cmap=cmap,vmin=0,vmax=1,aspect='auto',interpolation='bilinear',resample=True)
    ax.set_axis_off()
    fig.text(x+.007,y+.407-.032,chr(97+i),fontsize=9.5,fontweight='bold',ha='left',va='top',color='white',bbox={'facecolor':'#11172c','alpha':.5,'edgecolor':'none','pad':1.2})
ax=fig.add_axes([.962,.05,.022,.892]); values=np.linspace(0,1,193)
ax.pcolormesh([0,1],values,((values[:-1]+values[1:])/2)[:,None],cmap=cmap,vmin=0,vmax=1,shading='flat')
ax.set_axis_off()
fig.savefig(output/'attention_grid.pdf',dpi=290,pad_inches=0)
plt.close(fig)

wb=openpyxl.load_workbook(workbook,data_only=True,read_only=True)
rows=list(wb['Programme'].iter_rows(min_row=5,max_row=10,values_only=True)); weeks=np.arange(1,7)
names=['Survey + brief','Connection','Orders','Board + route','Install','Commission']
colors=['#58449B','#58449B','#A6A4A8','#8270AC','#343438','#343438']; ink='#292831'; light='#e6e4e9'
fig,ax=plt.subplots(figsize=(3.33,2.24),layout='constrained');ax.set_axisbelow(True)
ax.set_yticks(range(6),names);ax.invert_yaxis();ax.set_xticks(weeks);ax.set_xlim(.5,6.5);ax.set_xlabel('Week');ax.grid(axis='x',color=light,lw=.45)
for i in range(6):
    ax.barh(i,.79,left=i+.60,height=.51,color=colors[i]);ax.scatter(i+1.4,i,marker='D',color=ink,s=13,zorder=4)
ax.set_title('a  Programme',loc='left',fontweight='bold',fontsize=9.6)
fig.savefig(output/'programme_timeline.pdf',bbox_inches='tight',pad_inches=.032);plt.close(fig)
fig,ax=plt.subplots(figsize=(3.33,2.42),layout='constrained'); ax.set_axisbelow(True);ax.grid(axis='y',color=light,lw=.45)
costs=np.array([sum(row[3:7]) for row in rows])/1000;cum=np.cumsum(costs)
ax.bar(weeks,costs,width=.55,color='#9d99a5',edgecolor=ink,linewidth=.4,hatch='///',label='Weekly')
ax.plot(weeks,cum,color='#58449B',lw=1.15,marker='o',ms=3.2,label='Cumulative');ax.axhline(29.7,color='#38363f',ls=':',lw=.75,label='_nolegend_')
ax.set(xticks=weeks,xlabel='Week',ylabel='AUD thousands',ylim=(0,38));ax.legend(loc='upper left',ncol=2,fontsize=7.4,frameon=False,handlelength=1.5,handletextpad=.55)
ax.set_title('b  Commitments',loc='left',fontweight='bold',fontsize=9.6)
fig.savefig(output/'programme_commitments.pdf',bbox_inches='tight',pad_inches=.032);plt.close(fig)

scenarios=list(wb['Sensitivity'].iter_rows(min_row=5,max_row=11,values_only=True))
scenario_names=['Base','Zero export credit','Cheaper imports','Shade · proportional','Shade · self-use only','Inverter replacement','Combined downside']
panel,axis=plt.subplots(1,2,figsize=(6.75,3.67),layout='constrained',gridspec_kw={'width_ratios':[1.18,1]});a,b=axis
for x in axis:x.set_axisbelow(True);x.grid(axis='x' if x==a else 'y',color=light,lw=.5)
margin=np.asarray([row[8] for row in scenarios],float)/1000
bar=a.barh(np.arange(len(margin)),margin,color=['#58449B' if x>=0 else '#a6a4a8' for x in margin],height=.55)
for k,x in enumerate(margin):
    if x<0:bar[k].set_hatch('//');bar[k].set_edgecolor('#55505e');bar[k].set_linewidth(.4)
    a.text(x+(.10 if x>=0 else -.11),k,f'{x:+.2f}',ha='left' if x>=0 else 'right',va='center',fontsize=8.0,color=ink)
a.axvline(0,color=ink,lw=.67);a.set(yticks=np.arange(len(margin)),yticklabels=scenario_names,xlim=(-3.7,5.5),xlabel='Ten-year cost advantage of B (AUD thousands)');a.invert_yaxis();a.set_title('a  Cost sensitivity',loc='left',fontweight='bold',fontsize=10)
production=float(wb['Summary']['C6'].value); assert 8000<production<8500
base=scenarios[0]; ratios=(0.,float(base[2]),1.);rates=(float(base[3]),float(base[4]));t=np.linspace(0,.125,60)
for proportion,color,ls,name in zip(ratios,('#a6a4a8','#58449B','#343438'),(':','-','--'),('Exported','A2 mix','Self-used')):
    price=rates[1]+(rates[0]-rates[1])*proportion
    b.plot(100*t,t*production*price,ls=ls,c=color,label=name,lw=1.35)
    b.scatter(5,.05*production*price,s=17,c=color,zorder=3)
b.axvline(5,color='#9994a2',ls=':',lw=.7);b.set(xlabel='First-year generation restored (%)',ylabel='Annual gross value (AUD)',xlim=(0,12.5),ylim=(0,390));b.set_title('b  Value of restored yield',loc='left',fontweight='bold',fontsize=10);b.legend(loc='upper left',frameon=False,fontsize=8.1)
panel.savefig(output/'decision_sensitivity.pdf',bbox_inches='tight',pad_inches=.025);plt.close(panel)
