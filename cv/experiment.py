"""Supervised photovoltaic thermal-crop experiment and Grad-CAM export."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import csv
import json
import os
import sys

import numpy as np
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, classification_report,
                             confusion_matrix, f1_score, roc_auc_score)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import torch
from torch import nn
import torch.nn.functional as F

ROOT=Path(__file__).resolve().parent
SEED=25
CLASSES=['Nominal','Hot cell','Diode','Offline','Other']
GROUPS={
    'No-Anomaly':0,
    'Cell':1,'Cell-Multi':1,'Hot-Spot':1,'Hot-Spot-Multi':1,
    'Diode':2,'Diode-Multi':2,
    'Offline-Module':3,
    'Cracking':4,'Shadowing':4,'Soiling':4,'Vegetation':4,
}
torch.manual_seed(SEED)
torch.set_num_threads(4)
torch.set_num_interop_threads(1)

def official_records():
    raw=ROOT/'infrared.zip'
    nested=ROOT/'raptor_repo.zip'
    if raw.exists() and raw.stat().st_size==15_495_990:
        z=ZipFile(raw)
    elif nested.exists() and nested.stat().st_size>5_500_000:
        with ZipFile(nested) as outer:
            z=ZipFile(BytesIO(outer.read(next(n for n in outer.namelist() if n.endswith('InfraredSolarModules.zip')))))
    else:
        return
    metadata_name=next(n for n in z.namelist() if n.endswith('module_metadata.json') and '__MACOSX' not in n)
    meta=json.loads(z.read(metadata_name))
    prefix=metadata_name.removesuffix('module_metadata.json')
    for key,item in sorted(meta.items(),key=lambda row:int(row[0])):
        yield str(key),item['anomaly_class'],z.read(prefix+item['image_filepath'])

def prepare():
    data=[]
    source=official_records()
    first=next(source,None)
    fallback=False
    if first is None:raise RuntimeError('No official dataset archive: run python data/download_infrared.py first')
    import itertools
    for ident,tag,jpg in itertools.chain((first,),source):
        image=Image.open(BytesIO(jpg)).convert('L')
        # Common portrait orientation during training. Presentation rotates every tile 90 degrees.
        if image.size==(40,24):
            image=image.transpose(Image.Transpose.ROTATE_90)
        assert image.size==(24,40),image.size
        pix=np.asarray(image,dtype=np.uint8)
        tiny=np.asarray(image.resize((9,8),Image.Resampling.BILINEAR),dtype=np.int16)
        fingerprint=np.packbits(tiny[:,1:]>tiny[:,:-1]).tobytes().hex()
        # Deterministic exact dHash grouping. Identical pixels share the same fingerprint.
        data.append((ident,tag,GROUPS[tag],fingerprint,pix))
    assert len(data)==20_000,len(data)
    ids,labels,y,hashes,images=zip(*data)
    print('Dataset',len(images),'mirror',fallback,Counter(labels),flush=True)
    np.savez_compressed(ROOT/'dataset.npz',images=np.stack(images),y=y,hashes=hashes,labels=labels,ids=ids,mirror=fallback)
    return np.load(ROOT/'dataset.npz')

class Net(nn.Module):
    def __init__(self):
        super().__init__()
        def block(cin,cout,pool=False):
            layers=[nn.Conv2d(cin,cout,3,padding=1,bias=False),nn.BatchNorm2d(cout),nn.ReLU()]
            if pool:layers.append(nn.MaxPool2d(2))
            return layers
        self.features=nn.Sequential(*block(1,12,True),*block(12,24),*block(24,24,True),*block(24,40))
        self.head=nn.Sequential(nn.Dropout(.10),nn.Linear(80,5))
    def forward(self,x,return_act=False):
        act=self.features(x)
        pooled=torch.cat((act.mean(dim=(-2,-1)),act.amax(dim=(-2,-1))),dim=-1)
        logits=self.head(pooled)
        return (logits,act) if return_act else logits

def classification(y,probs):
    predicted=probs.argmax(1)
    binary=(y!=0).astype(int)
    return {'acc':float(accuracy_score(y,predicted)),
            'macrof1':float(f1_score(y,predicted,average='macro')),
            'balanced_acc':float(balanced_accuracy_score(y,predicted)),
            'auc':float(roc_auc_score(binary,1-probs[:,0])),
            'matrix':confusion_matrix(y,predicted,labels=np.arange(5)).tolist(),
            'per_class':classification_report(y,predicted,labels=np.arange(5),target_names=CLASSES,output_dict=True,zero_division=0)}

def main():
    if (ROOT/'dataset.npz').exists():d=np.load(ROOT/'dataset.npz')
    else:d=prepare()
    x,y,h,labels,ids=d['images'],d['y'],d['hashes'],d['labels'],d['ids']
    all_ids=np.arange(len(y))
    split=list(StratifiedGroupKFold(6,shuffle=True,random_state=SEED).split(all_ids,y,h))
    test=split[0][1]
    val=split[1][1]
    train=np.setdiff1d(all_ids,np.r_[test,val],assume_unique=True)
    assert sum(map(len,[train,val,test]))==len(y)
    assert not (set(h[train])&set(h[val]) or set(h[train])&set(h[test]) or set(h[test])&set(h[val]))
    print('Split counts',[(len(ix),np.bincount(y[ix]).tolist()) for ix in [train,val,test]],flush=True)
    f_x=torch.from_numpy(x.copy())[:,None].float()/255.
    mean=f_x[train].mean().item()
    std=f_x[train].std().item()
    points=(f_x-mean)/std
    target=torch.from_numpy(y.copy())
    with torch.no_grad():base_feat=F.avg_pool2d(f_x,kernel_size=4).flatten(1).numpy()
    baseline=make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=700,random_state=SEED))
    baseline.fit(base_feat[train],y[train])
    model=Net()
    opt=torch.optim.AdamW(model.parameters(),lr=.002,weight_decay=.001)
    gamma=torch.optim.lr_scheduler.CosineAnnealingLR(opt,T_max=16,eta_min=.00035)
    weights=np.sqrt(len(train)/(5*np.bincount(y[train]))).astype(np.float32)
    lossfn=nn.CrossEntropyLoss(weight=torch.from_numpy(weights))
    train_gen=torch.Generator().manual_seed(SEED)
    epochs=[]
    best_score=-1.
    best_epoch=None
    @torch.no_grad()
    def pred(idx):
        model.eval()
        return torch.cat([model(points[i]).softmax(-1) for i in np.array_split(idx,max(1,(len(idx)+255)//256))]).numpy()
    for epoch in range(1,17):
        model.train()
        loss_sum=0.
        for bb in torch.randperm(len(train),generator=train_gen).split(192):
            ind=train[bb.numpy()]
            opt.zero_grad(set_to_none=True)
            loss=lossfn(model(points[ind]),target[ind])
            loss.backward();opt.step()
            loss_sum+=loss.item()*len(ind)
        gamma.step()
        pv=pred(val)
        macro=float(f1_score(y[val],pv.argmax(1),average='macro'))
        epochs.append({'epoch':epoch,'loss':loss_sum/len(train),'val_f1':macro})
        print(f'{epoch:02d} loss {loss_sum/len(train):.4f} val_macro_F1 {macro:.4f}',flush=True)
        if macro>best_score:
            best_score=macro;best_epoch=epoch
            torch.save(model.state_dict(),ROOT/'ir_model.pt')
    model.load_state_dict(torch.load(ROOT/'ir_model.pt',weights_only=True))
    valp=pred(val)
    testp=pred(test)
    basep=baseline.predict_proba(base_feat[test])
    results={ 'seed':SEED,'mirror':bool(d['mirror']),'classes':CLASSES,'train':len(train),'val':len(val),'test':len(test),'fingerprints':len(np.unique(h)),
            'best_epoch':best_epoch,'best_val_f1':best_score,'epoch_history':epochs,
            'normalisation':[mean,std],'groups':GROUPS,'train_support':np.bincount(y[train]).tolist(),
            'val_support':np.bincount(y[val]).tolist(),'test_support':np.bincount(y[test]).tolist(),
            'params':sum(p.numel() for p in model.parameters()),
            'cnn':classification(y[test],testp),'baseline':classification(y[test],basep)}
    binary_val=(y[val]!=0)
    val_scores=1-valp[:,0]
    grid=np.linspace(.05,.95,91)
    threshold=float(max(grid,key=lambda t:(balanced_accuracy_score(binary_val,val_scores>=t),-abs(t-.5))))
    binary=(y[test]!=0)
    test_scores=1-testp[:,0]
    tn,fp,fn,tp=confusion_matrix(binary,test_scores>=threshold,labels=[False,True]).ravel()
    results['screen']={'threshold':threshold,'tn':int(tn),'fp':int(fp),'fn':int(fn),'tp':int(tp),
                       'specificity':float(tn/(tn+fp)),'sensitivity':float(tp/(tp+fn))}
    results['subgroups']=[]
    testpred=testp.argmax(1)
    for tag,group in GROUPS.items():
       mask=labels[test]==tag
       results['subgroups'].append({'source':tag,'group':CLASSES[group],'n':int(mask.sum()),
                   'recall':float(((testpred==group)&mask).sum()/mask.sum()),
                   'flag_rate':float(((test_scores>=threshold)&mask).sum()/mask.sum())})

    # Choose five correct examples at median confidence within specified original types,
    # then one missed anomaly for a failure case. Samples are test-only.
    requested=[('No-Anomaly',0,True),('Cell',1,True),('Diode',2,True),
               ('Offline-Module',3,True),('Shadowing',4,True),('Cell',1,False)]
    figures=[]
    final_choices=[]
    for tag,gt,good in requested:
        mask=(labels[test]==tag)&(testpred==gt if good else testpred==0)
        if not mask.any():mask=(y[test]==gt)&(testpred==gt if good else testpred!=gt)
        inds=np.where(mask)[0]
        assert len(inds)
        vals=testp[inds,testpred[inds]]
        i=inds[np.argmin(abs(vals-np.median(vals)))]
        final_choices.append(int(i))
        source_idx=test[i]
        raw=x[source_idx]
        img=points[source_idx:source_idx+1].clone().requires_grad_(True)
        pred_label=int(testpred[i])
        logits,maps=model(img,return_act=True)
        grad=torch.autograd.grad(logits[0,pred_label],maps)[0][0]
        heat=(maps[0]*grad.mean((-2,-1))[:,None,None]).sum(0).relu().detach()
        heat=F.interpolate(heat[None,None],size=raw.shape,mode='bilinear',align_corners=False)[0,0].numpy()
        heat=heat/max(1e-8,float(heat.max()))
        figures.append({'id':str(ids[source_idx]),'label':str(labels[source_idx]),'target':CLASSES[y[source_idx]],'prediction':CLASSES[pred_label],
                        'confidence':float(testp[i,pred_label]),'image':raw.tolist(),'heat':heat.tolist(),
                        'score_flag':float(test_scores[i])})
    results['examples']=[{k:v for k,v in f.items() if k not in ('image','heat')} for f in figures]
    (ROOT/'examples.json').write_text(json.dumps(figures))
    (ROOT/'metrics.json').write_text(json.dumps(results,indent=2))
    with (ROOT/'held_out_predictions.csv').open('w',newline='') as csvfile:
        wr=csv.writer(csvfile)
        wr.writerow(['sample_id','source_label','expected_group','cnn_group','linear_group','p_anomaly',*('p_'+s.lower().replace(' ','_') for s in CLASSES)])
        for j,i in enumerate(test):
            wr.writerow([ids[i],labels[i],CLASSES[y[i]],CLASSES[testpred[j]],CLASSES[basep[j].argmax()],float(test_scores[j]),*map(float,testp[j])])
    print(json.dumps({k:results[k] for k in ['best_epoch','params','screen']},indent=2),flush=True)

if __name__=='__main__':main()
