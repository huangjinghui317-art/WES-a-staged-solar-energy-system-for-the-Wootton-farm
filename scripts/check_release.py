"""Check released evidence with the standard library; no training/downloads."""
from pathlib import Path
from hashlib import sha256
import ast
import csv
import importlib.util
import json
import math

ROOT = Path(__file__).resolve().parents[1]

def rows(name):
    with (ROOT/'cv'/name).open() as f:return list(csv.DictReader(f))

def main():
    for line in (ROOT/'SHA256SUMS').read_text().splitlines():
        digest,name=line.split('  ',1)
        assert sha256((ROOT/name).read_bytes()).hexdigest()==digest, f'Hash mismatch: {name}'
    for path in ROOT.rglob('*.py'):
        if '.git' not in path.parts:ast.parse(path.read_text(),filename=str(path))
    for path in ROOT.rglob('*.json'):
        if '.git' not in path.parts:json.loads(path.read_text())
    metric=json.loads((ROOT/'cv/metrics.json').read_text())
    held,base,ablation=map(rows,['held_out_predictions.csv','baseline_binary_test.csv','ablation_test.csv'])
    ids=[[r['sample_id'] for r in data] for data in (held,base,ablation)]
    assert ids[0]==ids[1]==ids[2] and len(set(ids[0]))==len(held)==metric['test']==3301
    classes=metric['classes'];matrix=[[0]*5 for _ in range(5)]
    tn=fp=fn=tp=0
    for r in held:
        i,j=classes.index(r['expected_group']),classes.index(r['cnn_group']);matrix[i][j]+=1
        probabilities=[float(r['p_'+k.lower().replace(' ','_')]) for k in classes]
        assert math.isclose(sum(probabilities),1,abs_tol=1e-6)
        assert math.isclose(1-probabilities[0],float(r['p_anomaly']),abs_tol=1e-6)
        truth=i!=0;flag=float(r['p_anomaly'])>=metric['screen']['threshold']
        if truth and flag:tp+=1
        elif truth:fn+=1
        elif flag:fp+=1
        else:tn+=1
    assert matrix==metric['cnn']['matrix']
    accuracy=sum(matrix[k][k] for k in range(5))/len(held)
    f1=[]
    for k in range(5):
        denominator=sum(matrix[k])+sum(row[k] for row in matrix)
        f1.append(2*matrix[k][k]/denominator if denominator else 0.)
    assert math.isclose(accuracy,metric['cnn']['acc'],abs_tol=1e-12)
    assert math.isclose(sum(f1)/5,metric['cnn']['macrof1'],abs_tol=1e-12)
    assert [tn,fp,fn,tp]==[metric['screen'][k] for k in ['tn','fp','fn','tp']]
    index={r['sample_id']:r for r in held}
    for name in ['examples.json','screen_cases.json']:
        for e in json.loads((ROOT/'cv'/name).read_text()):
            row=index[e['id']]
            assert row['source_label']==e['label'] and row['cnn_group']==e['prediction']
    with (ROOT/'data/classes.csv').open() as f:
        assert sum(int(r['count']) for r in csv.DictReader(f))==20000
    spec=importlib.util.spec_from_file_location('wes_energy',ROOT/'energy/reproduce.py')
    energy=importlib.util.module_from_spec(spec);spec.loader.exec_module(energy)
    _,summary,variants=energy.calculate(json.loads((ROOT/'energy/inputs.json').read_text()))
    assert max(variants,key=lambda r:r['score'])['id']=='2.1'
    print(f'PASS: {len(ids[0])} aligned predictions; accuracy={accuracy:.6f}; macro-F1={sum(f1)/5:.6f}')
    print(f'PASS: TN={tn} FP={fp} FN={fn} TP={tp}; 3 energy cases; selected suboption 2.1')
    print('PASS: manifest, source syntax, JSON, class counts and selected evidence IDs')

if __name__=='__main__':main()
