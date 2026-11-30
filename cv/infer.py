"""Run the released classifier on a 24x40 or 40x24 grayscale thermal crop."""
from pathlib import Path
import argparse
import json
import numpy as np
from PIL import Image
import torch
import torch.nn.functional as F
from experiment import Net, CLASSES

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image',type=Path)
    parser.add_argument('--heatmap',type=Path,help='Optional normalized Grad-CAM .npy output')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    meta = json.loads((root/'metrics.json').read_text())
    image = Image.open(args.image).convert('L')
    if image.size==(40,24):image=image.transpose(Image.Transpose.ROTATE_90)
    if image.size!=(24,40):
        raise ValueError('Expected a single-module crop of 24x40 or 40x24 pixels; crop and rectify first.')
    x = torch.from_numpy(np.asarray(image).copy())[None,None].float()/255
    mean,std = meta['normalisation'];x=(x-mean)/std
    model = Net()
    model.load_state_dict(torch.load(root/'ir_model.pt',map_location='cpu',weights_only=True))
    model.eval()
    logits,features = model(x,return_act=True)
    probabilities = logits.softmax(1)[0]
    predicted = int(probabilities.argmax());score=float(1-probabilities[0])
    if args.heatmap:
        gradient=torch.autograd.grad(logits[0,predicted],features)[0]
        cam=(features*gradient.mean((-2,-1),keepdim=True)).sum(1,keepdim=True).relu()
        cam=F.interpolate(cam,size=(40,24),mode='bilinear',align_corners=False)[0,0].detach().numpy()
        cam=cam/max(1e-8,float(cam.max()))
        args.heatmap.parent.mkdir(parents=True,exist_ok=True);np.save(args.heatmap,cam)
    print(json.dumps({'predicted_group':CLASSES[predicted],'probabilities':dict(zip(CLASSES,map(float,probabilities))),
                      'anomaly_score':score,'screen_threshold':meta['screen']['threshold'],
                      'review_flag':score>=meta['screen']['threshold']},indent=2))

if __name__ == '__main__':main()
