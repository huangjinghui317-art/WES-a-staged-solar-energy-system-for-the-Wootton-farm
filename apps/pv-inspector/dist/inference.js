// MIT · Exact architecture of the released WES CompactCNN, CPU Float32 inference.
// No image leaves the browser. No external inference API or runtime dependency.
export class InspectorModel {
  constructor(model) {
    this.meta = model;
    this.t = Object.fromEntries(Object.entries(model.tensors).map(([k,v])=>[k,Float32Array.from(v.data)]));
  }
  static async load(url = './assets/model.json') {
    const response = await fetch(url);
    if (!response.ok) throw new Error('模型文件加载失败');
    return new InspectorModel(await response.json());
  }
  infer(pixels) {
    if (pixels.length !== 960) throw new Error('输入必须是 40×24 灰度组件');
    const start = performance.now();
    const [mean,std] = this.meta.normalisation;
    let a = Float32Array.from(pixels,x=>(x/255-mean)/std);
    a = this.block(a,1,12,40,24,0,1);
    a = pool(a,12,40,24);
    a = this.block(a,12,24,20,12,4,5);
    a = this.block(a,24,24,20,12,7,8);
    a = pool(a,24,20,12);
    a = this.block(a,24,40,10,6,11,12);
    const w = this.t['head.1.weight'], b = this.t['head.1.bias'];
    const pooled = new Float32Array(80);
    for(let c=0;c<40;c++) {
      let sum=0, max=-Infinity;
      for(let i=0;i<60;i++){const value=a[c*60+i];sum+=value;max=Math.max(max,value);}
      pooled[c]=sum/60;pooled[c+40]=max;
    }
    const logits = new Float32Array(5);
    for(let c=0;c<5;c++){let sum=b[c];for(let i=0;i<80;i++)sum+=w[c*80+i]*pooled[i];logits[c]=sum;}
    const maximum=Math.max(...logits), exp=Array.from(logits,z=>Math.exp(z-maximum)), total=exp.reduce((a,b)=>a+b,0);
    const probabilities=exp.map(v=>v/total);
    const predicted=probabilities.indexOf(Math.max(...probabilities));
    // For GAP+GMP+linear, the spatial mean of the logit gradient has this closed form.
    // This matches autograd Grad-CAM on the final post-ReLU 40×10×6 feature map.
    const cam=new Float32Array(60);
    let highest=0;
    for(let i=0;i<60;i++){
      let value=0;
      for(let c=0;c<40;c++)value+=a[c*60+i]*(w[predicted*80+c]+w[predicted*80+c+40])/60;
      cam[i]=Math.max(0,value);highest=Math.max(highest,cam[i]);
    }
    if(highest>0)for(let i=0;i<60;i++)cam[i]/=highest;
    const heat=bilinear(cam,6,10,24,40),peak=Math.max(...heat);if(peak>0)for(let i=0;i<heat.length;i++)heat[i]/=peak;
    return {probabilities,predicted,score:1-probabilities[0],cam:heat,
      elapsed:performance.now()-start,source:'wes-cnn-f32-v1',threshold:this.meta.threshold};
  }
  block(input,cin,cout,h,w,conv,bn){
    const kernel=this.t[`features.${conv}.weight`], gamma=this.t[`features.${bn}.weight`],beta=this.t[`features.${bn}.bias`];
    const mean=this.t[`features.${bn}.running_mean`],variance=this.t[`features.${bn}.running_var`];
    const output=new Float32Array(cout*h*w), area=h*w;
    for(let oc=0;oc<cout;oc++){
      const scale=gamma[oc]/Math.sqrt(variance[oc]+1e-5);
      for(let y=0;y<h;y++)for(let x=0;x<w;x++){
        let sum=0;
        for(let ic=0;ic<cin;ic++)for(let ky=0;ky<3;ky++){
          const yy=y+ky-1;if(yy<0||yy>=h)continue;
          for(let kx=0;kx<3;kx++){
            const xx=x+kx-1;if(xx<0||xx>=w)continue;
            sum+=input[ic*area+yy*w+xx]*kernel[((oc*cin+ic)*3+ky)*3+kx];
          }
        }
        // The convolution and BN layers have separate Float32 outputs in Torch.
        output[oc*area+y*w+x]=Math.max(0,(Math.fround(sum)-mean[oc])*scale+beta[oc]);
      }
    }
    return output;
  }
}
function pool(a,c,h,w){
  const hh=h/2,ww=w/2,out=new Float32Array(c*hh*ww);
  for(let k=0;k<c;k++)for(let y=0;y<hh;y++)for(let x=0;x<ww;x++){
    const i=k*h*w+y*2*w+x*2;
    out[k*hh*ww+y*ww+x]=Math.max(a[i],a[i+1],a[i+w],a[i+w+1]);
  }
  return out;
}
export function bilinear(a,sw,sh,dw,dh){
  const out=new Float32Array(dw*dh);
  for(let y=0;y<dh;y++)for(let x=0;x<dw;x++){
    const sx=Math.max(0,(x+.5)*sw/dw-.5),sy=Math.max(0,(y+.5)*sh/dh-.5);
    const x0=Math.floor(sx),y0=Math.floor(sy),x1=Math.min(sw-1,x0+1),y1=Math.min(sh-1,y0+1);
    const dx=sx-x0,dy=sy-y0;
    out[y*dw+x]=(a[y0*sw+x0]*(1-dx)+a[y0*sw+x1]*dx)*(1-dy)+(a[y1*sw+x0]*(1-dx)+a[y1*sw+x1]*dx)*dy;
  }
  return out;
}
export function grayscale(imageData){
  const {data,width,height}=imageData,a=new Uint8Array(width*height);
  for(let i=0;i<a.length;i++)a[i]=Math.round(.299*data[i*4]+.587*data[i*4+1]+.114*data[i*4+2]);
  return a;
}
export function toPortrait(pixels,w,h){
  if(w<=h)return Uint8Array.from(bilinear(pixels,w,h,24,40),Math.round);
  // PIL ROTATE_90: landscape 40×24 becomes portrait 24×40 counter-clockwise.
  const rotated=new Uint8Array(w*h);
  for(let y=0;y<h;y++)for(let x=0;x<w;x++)rotated[(w-1-x)*h+y]=pixels[y*w+x];
  return Uint8Array.from(bilinear(rotated,h,w,24,40),Math.round);
}
export function mapLandscape(cam){
  const out=new Float32Array(960);
  // Inverse of preprocessing: rotate the portrait map clockwise.
  for(let y=0;y<40;y++)for(let x=0;x<24;x++)out[x*40+(39-y)]=cam[y*24+x];
  return out;
}
const stops=[[0,[9,17,63]],[.20,[24,54,164]],[.40,[2,168,231]],[.55,[32,220,205]],[.71,[247,227,57]],[.87,[246,140,30]],[1,[182,32,25]]];
export function heatColor(v){
  v=Math.max(0,Math.min(1,v));
  for(let i=1;i<stops.length;i++)if(v<=stops[i][0]){
    const [l,a]=stops[i-1],[r,b]=stops[i],t=(v-l)/(r-l);
    return a.map((value,j)=>Math.round(value+(b[j]-value)*t));
  }
  return stops.at(-1)[1];
}
export function sobel(pixels,w,h){
  const out=new Float32Array(w*h);let max=0;
  for(let y=1;y<h-1;y++)for(let x=1;x<w-1;x++){
    const i=y*w+x,a=pixels;
    const gx=-a[i-w-1]+a[i-w+1]-2*a[i-1]+2*a[i+1]-a[i+w-1]+a[i+w+1];
    const gy=-a[i-w-1]-2*a[i-w]-a[i-w+1]+a[i+w-1]+2*a[i+w]+a[i+w+1];
    out[i]=Math.hypot(gx,gy);max=Math.max(max,out[i]);
  }
  if(max)for(let i=0;i<out.length;i++)out[i]/=max;
  return out;
}
