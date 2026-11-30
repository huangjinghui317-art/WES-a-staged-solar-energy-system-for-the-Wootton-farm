"""Recover baseline scores and evaluate fixed-model Grad-CAM rank ablations."""
from pathlib import Path
import csv
import json
import numpy as np
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import torch
import torch.nn.functional as F
from experiment import Net, SEED

ROOT = Path(__file__).resolve().parent
source = np.load(ROOT/'dataset.npz')
images, y, hashes, ids = (source[k] for k in ('images','y','hashes','ids'))
folds = list(StratifiedGroupKFold(6, shuffle=True, random_state=SEED).split(np.arange(len(y)), y, hashes))
test, val = folds[0][1], folds[1][1]
train = np.setdiff1d(np.arange(len(y)), np.r_[test,val], assume_unique=True)
metadata = json.loads((ROOT/'metrics.json').read_text())
with (ROOT/'held_out_predictions.csv').open() as f:
    rows = list(csv.DictReader(f))
assert list(ids[test]) == [r['sample_id'] for r in rows]
raw = torch.tensor(images.copy())[:,None].float()/255
mean, std = raw[train].mean(), raw[train].std()
baseline_input = F.avg_pool2d(raw, kernel_size=4).flatten(1).numpy()
baseline = make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=700,random_state=SEED))
baseline.fit(baseline_input[train], y[train])
base = 1-baseline.predict_proba(baseline_input[test])[:,0]
assert abs(roc_auc_score(y[test]!=0,base)-metadata['baseline']['auc'])<1e-8
model = Net()
model.load_state_dict(torch.load(ROOT/'ir_model.pt',weights_only=True,map_location='cpu'))
model.eval()

ablation_rows = []
for block in np.array_split(test, 26):
    points = (raw[block]-mean)/std
    logits, maps = model(points,return_act=True)
    pred = logits.argmax(-1)
    scores = logits.gather(1,pred[:,None]).squeeze(1)
    grad = torch.autograd.grad(scores.sum(),maps)[0]
    cam = (maps*grad.mean((-2,-1),keepdim=True)).sum(1,keepdim=True).relu().detach()
    order = cam.flatten(1).argsort(dim=1,descending=True,stable=True)
    prob = logits.softmax(-1).gather(1,pred[:,None]).squeeze(1).detach()
    neutral = points.flatten(1).median(1).values.view(-1,1,1,1)
    rec = {'base':prob.numpy()}
    for percent in (10,20,30):
        for mode,rank in [('high',order[:,:percent*60//100]),('low',order[:,-percent*60//100:])]:
            mask = torch.zeros_like(order,dtype=torch.bool).scatter_(1,rank,True).view(len(block),1,10,6)
            replace = F.interpolate(mask.float(),size=(40,24),mode='nearest').bool()
            with torch.no_grad():
                prob2 = model(torch.where(replace,neutral,points)).softmax(-1).gather(1,pred[:,None]).squeeze(1)
            rec[mode+str(percent)]=(prob-prob2).numpy()
    for j,i in enumerate(block):
        ablation_rows.append([str(ids[i]),int(y[i]),int(pred[j]),int(cam[j].max().item()>0),*(float(rec[k][j]) for k in rec)])

with (ROOT/'ablation_test.csv').open('w',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['sample_id','expected','predicted','positive_cam',*rec]); writer.writerows(ablation_rows)
with (ROOT/'baseline_binary_test.csv').open('w',newline='') as f:
    writer=csv.writer(f); writer.writerow(['sample_id','baseline_anomaly_score']); writer.writerows(zip(ids[test],base))
net = np.array([float(r['p_anomaly']) for r in rows]); truth = y[test]!=0
extra={name:{'ap':average_precision_score(truth,p),'brier':brier_score_loss(truth,p)}
       for name,p in [('cnn',net),('baseline',base)]}
extra['test_prevalence']=float(truth.mean())
arr=np.array([r[1:] for r in ablation_rows],dtype=float)
extra['ablation_correct_positive']={}
for group,label in enumerate(metadata['classes']):
    m=(arr[:,0]==group)&(arr[:,1]==group)&(arr[:,2]==1)
    med=np.median(arr[m,4:],axis=0)
    extra['ablation_correct_positive'][label]={'n':int(m.sum()),'med_drop':med.tolist(),
      'median_paired_high_low_20':float(np.median(arr[m,6]-arr[m,7]))}
(ROOT/'extra_metrics.json').write_text(json.dumps(extra,indent=2))
print(json.dumps(extra,indent=2))

# Boundary cases: compare the class-logit map with the binary anomaly-logit map.
selected_cases=[]
expected_names=source['labels'][test]
threshold=metadata['screen']['threshold']
case_rules=[('No-Anomaly',True,'Nominal flagged'),('Cell',False,'Cell missed'),
            ('Diode',False,'Diode missed'),('Offline-Module',False,'Offline missed'),
            ('Shadowing',False,'Shade missed'),('Cracking',True,'Crack flagged')]
for tag,flag,title in case_rules:
    candidates=np.flatnonzero((expected_names==tag)&((net>=threshold)==flag))
    mid=np.median(net[candidates]); j=int(candidates[np.argmin(abs(net[candidates]-mid))]); i=test[j]
    points=((raw[i:i+1]-mean)/std).requires_grad_(True)
    logits,maps=model(points,return_act=True)
    k=int(logits.argmax(1).item())
    def positive_map(score,retain_graph=False):
        gradient=torch.autograd.grad(score,maps,retain_graph=retain_graph)[0]
        at=(maps*gradient.mean((-2,-1),keepdim=True)).sum(1,keepdim=True).relu().detach()
        at=F.interpolate(at,size=(40,24),mode='bilinear',align_corners=False)[0,0].numpy()
        return (at/max(1e-8,float(at.max()))).tolist()
    selected_cases.append({'id':str(ids[i]),'label':tag,'title':title,'score':float(net[j]),
       'prediction':metadata['classes'][k],'image':images[i].tolist(),
       'class_cam':positive_map(logits[0,k],True),
       'screen_cam':positive_map(torch.logsumexp(logits[0,1:],0)-logits[0,0])})
(ROOT/'screen_cases.json').write_text(json.dumps(selected_cases))
