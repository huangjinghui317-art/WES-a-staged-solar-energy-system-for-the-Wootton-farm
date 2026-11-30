"""Quote-risk subcases of the three A2 designs, using the A3 workbook basis."""
from pathlib import Path
import sys,csv,json
import numpy as np
import openpyxl
w=openpyxl.load_workbook(sys.argv[1],data_only=True,read_only=True);out=Path(sys.argv[2])
rows=[]
for family,column in enumerate(('B','C','D'),1):
    capital=float(w['Summary'][column+'5'].value);cost=float(w['Summary'][column+'13'].value)
    for sub,uplift in enumerate((0,.10,.15),1):
        rows.append({'id':f'{family}.{sub}','family':family,'uplift':uplift,'capital':capital*(1+uplift),'lcc':cost+capital*uplift,
          'carbon':float(w['Summary'][column+'17'].value),'imports':float(w['Summary'][column+'14'].value)/1000,
          'weeks':float(w['Summary'][column+'20'].value),'reserve':float(w['Summary'][column+'19'].value)})
keys=['lcc','carbon','capital','imports','weeks','reserve'];weights=np.array([.35,.20,.10,.10,.15,.10]);x=np.array([[r[k] for k in keys] for r in rows]);v=(x.max(0)-x)/(x.max(0)-x.min(0));v[:,-1]=1-v[:,-1]
for i,r in enumerate(rows):r['score']=float(v[i]@weights);r['best_count']=int(np.isclose(v[i],1).sum())
assert max(rows,key=lambda r:r['score'])['id']=='2.1'
with (out/'variant_comparison.csv').open('w',newline='') as f:
 wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
tex=r'''\heading{appdvariants}{Appendix D. Suboptions and the final selection}
\topic{D.4 Nine comparable procurement cases}
Each family has three suboptions with the same equipment and service scope. Suboption .1 uses the base capital allowance; .2 applies a 10\% capital uplift; .3 applies 15\%. These are the quotation-risk cases carried from A2. The table retains six engineering and economic indicators, so price risk does not silently change the energy model.\par
\tabletitle{Table D4}{Three-family, nine-case comparison. Capital and LCC are in AUD thousands, carbon in t CO\textsubscript{2}e, imports in MWh over ten years, duration in weeks and initial reserved backup in hours at 0.3 kW. Bold values are best across the displayed cases, including ties.}
{\tfont\setlength{\tabcolsep}{4.1pt}\noindent\begin{tabularx}{\linewidth}{@{}Lrrrrrrr@{}}\toprule
\textbf{Family / case} & \textbf{Capital $\downarrow$} & \textbf{LCC $\downarrow$} & \textbf{Carbon $\downarrow$} & \textbf{Import $\downarrow$} & \textbf{Weeks $\downarrow$} & \textbf{Backup $\uparrow$} & \textbf{Score $\uparrow$}\\\midrule
'''
for i,r in enumerate(rows):
    lab=('1 Grid + efficiency','2 PV + efficiency','3 PV + battery')[r['family']-1] if i%3==0 else ''
    vals=[r['capital']/1000,r['lcc']/1000,r['carbon'],r['imports'],r['weeks'],r['reserve'],r['score']]
    order=[2,0,1,3,4,5];formatted=[]
    for j,val in enumerate(vals):
        t=f'{val:.3f}' if j==6 else f'{val:.2f}' if j in (0,1,2,3,5) else f'{val:.0f}'
        bold=(j==6 and r['id']=='2.1') or (j<6 and np.isclose(v[i,order[j]],1))
        formatted.append(r'\textbf{'+t+'}' if bold else t)
    tex+=(lab+r'\newline '+r'\textbf{'+r['id']+'}' if r['id']=='2.1' else lab+r'\newline '+r['id'])+' & '+' & '.join(formatted)+r'\\'+'\n'
tex+=r'''\bottomrule\end{tabularx}\par}
\vspace{10pt}
\colstart
\topic{D.5 Decision rule}
Min--max normalisation uses the full nine-case set. Weights are 0.35 for cost, 0.20 for climate, 0.10 for capital, 0.10 for imports, 0.15 for delivery and 0.10 for reserve. These are explicit design-screening preferences. Reverse the reserve scale because greater backup is preferred. The weighted sum selects \textbf{2.1}, the base 6 kWp solar design, with its cost advantage and moderate capital requirement.

A best-column count describes individual extremes; the weighted decision accounts for the household's trade-offs. Storage leads climate, imports and reserve. Grid-only supply leads capital and delivery. Solar leads cost. These are scenario comparisons on a common model basis.\par
\colbreak
\topic{D.6 What is selected}
The selected suboption is Option B with the baseline capital scope, twelve modules, two MPPT strings and timed local hot-water control. The review requires a firm roof and network offer and a costed quote before release. The two uplift cases show the value of retaining a defined scope and contingency.

The score extends the four-criterion A2 appraisal to six indicators. It is a sensitivity screen: capital and imports partly overlap the lifecycle cost result. Reconfirm weights with the household and apply mandatory service requirements before ranking. Keep this internal best-value comparison separate from claims about the state of the art in the wider literature.\par
\colend
\newpage
'''
(out/'variant_table.tex').write_text(tex)
print([(r['id'],round(r['score'],3),r['best_count']) for r in rows])
