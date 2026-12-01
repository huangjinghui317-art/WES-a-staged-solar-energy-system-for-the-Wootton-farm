import {grayscale,toPortrait,mapLandscape,heatColor,sobel} from './inference.js';
const $=id=>document.getElementById(id), $$=query=>[...document.querySelectorAll(query)];
const names=['正常组件','电池片热斑','旁路二极管','组件离线','其他异常'];
const state={assets:[],active:null,selected:null,view:'overlay',tool:'select',zoom:1,pan:{x:0,y:0},threshold:.58,opacity:.58,bounds:true,uncertain:true,ready:false,busy:false,cancel:false,compare:false,split:.5,logs:[],tab:'regions'};
let toastTimer,drag=null,transform={x:0,y:0,s:1},requestId=0,frame=0,dragDepth=0;
const pending=new Map(), viewport=$('viewport'),canvas=$('sceneCanvas'),ctx=canvas.getContext('2d');
const worker=new Worker('./model-worker.js',{type:'module'});
worker.onmessage=({data})=>{
  if(data.type==='ready'){state.ready=true;$('modelStatus').classList.remove('loading');$('modelStatus').lastElementChild.textContent='本地模型就绪';renderInspector();return;}
  if(data.type==='error'&&!data.id){$('modelStatus').lastElementChild.textContent='模型加载失败';toast(data.error);return;}
  const p=pending.get(data.id);if(p){pending.delete(data.id);data.type==='error'?p.reject(new Error(data.error)):p.resolve(data.result);}
};
worker.onerror=()=>{$('modelStatus').lastElementChild.textContent='模型加载失败';toast('无法启动推理，请使用 HTTP 服务打开工作台');for(const p of pending.values())p.reject(new Error('推理进程不可用'));pending.clear();};
$('modelStatus').classList.add('loading');worker.postMessage({type:'load'});
const current=()=>state.assets.find(a=>a.id===state.active);
const region=()=>current()?.regions.find(r=>r.id===state.selected);
const uid=()=>globalThis.crypto?.randomUUID?.()??`id-${Date.now()}-${Math.random().toString(16).slice(2)}`;
const escape=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pct=v=>`${Math.round(v*100)}%`;
function toast(message){$('toast').textContent=message;$('toast').hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').hidden=true,3800);}
function log(message){state.logs.unshift({time:new Date().toLocaleTimeString('zh-CN',{hour12:false}),message});if(state.logs.length>100)state.logs.pop();renderLogs();}
function status(message){$('statusMessage').innerHTML='<span class="status-light"></span>'+escape(message);}
function review(result){return !!result&&(result.score>=state.threshold||(state.uncertain&&Math.max(...result.probabilities)<.5));}
function resultBadge(r){if(!r.result)return ['待分析',''];if(state.uncertain&&Math.max(...r.result.probabilities)<.5)return ['低置信度','uncertain'];return review(r.result)?['待复核','flag']:['正常','ok'];}
function selectAsset(id){state.active=id;state.selected=current()?.regions[0]?.id??null;state.zoom=1;state.pan={x:0,y:0};state.compare=false;renderAll();}
function selectRegion(id){state.selected=id;renderResults();renderInspector();draw();}
function renderAssets(){
  const query=$('assetSearch').value.toLowerCase();
  $('assetList').innerHTML=state.assets.filter(a=>a.name.toLowerCase().includes(query)).map(a=>{
    const done=a.regions.filter(r=>r.result).length,flags=a.regions.filter(r=>review(r.result)).length;
    const label=flags?`${flags} 待复核`:done?`${done} 已分析`:'未分析';
    return `<div class="asset-item ${state.active===a.id?'selected':''}" data-asset="${a.id}" role="button" tabindex="0" aria-label="${escape(a.name)}"><img class="asset-thumb" alt="" src="${a.thumbnail}"><div class="asset-text"><strong title="${escape(a.name)}">${escape(a.name)}</strong><small class="${flags?'flagged':done?'completed':''}">${a.width} × ${a.height}<span>·</span>${label}</small></div><button class="asset-remove" data-remove="${a.id}" title="移除图像" aria-label="移除 ${escape(a.name)}">×</button></div>`;
  }).join('');
  $('assetCount').textContent=state.assets.length;$('sessionCount').textContent=`${state.assets.length} 个图像`;
  $('sessionFlagCount').textContent=`${state.assets.flatMap(a=>a.regions).filter(r=>review(r.result)).length} 待复核`;
}
function renderResults(){
  const a=current();$('regionCount').textContent=a?.regions.length??0;
  $('resultRows').innerHTML=a?.regions.length?a.regions.map(r=>{const [label,kind]=resultBadge(r);return `<tr data-region="${r.id}" class="${state.selected===r.id?'selected':''}"><td>${r.id}</td><td>${r.result?names[r.result.predicted]:'—'}</td><td class="mono">${r.result?r.result.score.toFixed(3):'—'}</td><td><span class="table-badge ${kind}">${label}</span></td></tr>`;}).join(''):'<tr><td colspan="4" style="color:#777e8b;padding-top:19px">框选图像中的光伏组件，或使用网格工具。</td></tr>';
  $('deleteRegion').disabled=!region();
}
function renderLogs(){ $('historyList').innerHTML=state.logs.length?state.logs.map(x=>`<div><span class="history-time">${x.time}</span>${escape(x.message)}</div>`).join(''):'尚无运行记录';}
function renderInspector(){
  const a=current(),r=region(),res=r?.result;
  $('selectionId').textContent=r?.id??'—';$('predictionTitle').textContent=res?names[res.predicted]:'等待分析';
  const [label,kind]=r?resultBadge(r):['READY',''];$('resultState').textContent=res?label:'READY';$('resultState').className='result-state '+kind;
  $('anomalyScore').innerHTML=(res?res.score.toFixed(3):'—')+'<small>/ 1</small>';
  $('classConfidence').innerHTML=(res?(Math.max(...res.probabilities)*100).toFixed(1):'—')+'<small>%</small>';
  $('classBars').innerHTML=names.map((n,i)=>`<div class="class-bar-row ${res?.predicted===i?'active':''}"><span>${n}</span><div class="bar-track"><i style="width:${res?res.probabilities[i]*100:0}%"></i></div><output>${res?pct(res.probabilities[i]):'—'}</output></div>`).join('');
  $('inputType').value=a?.color?'color':'ir';$('inputType').disabled=!a;
  $('latency').textContent=res?`${Math.round(res.elapsed)} ms`:'— ms';$('inputShape').textContent=r?`选区 ${Math.round(r.w)} × ${Math.round(r.h)}`:'输入 40 × 24';
  $('runButton').disabled=!state.ready||(!state.busy&&(!a||a.color||!r));$('runButton').classList.toggle('busy',state.busy);
  $('runButton').querySelector('span').textContent=state.busy?'停止分析':'分析当前组件';
  $('batchButton').disabled=!state.ready||state.busy||!state.assets.length;
  const notice=a?.color?'彩色图像仅支持选区和边缘预览。请导入灰度红外组件图进行分类。':a&&!a.regions.length?'框选单个组件，或使用网格拆分。':'';
  $('inputNoticeText').textContent=notice;$('inputNotice').hidden=!notice;$('wholeImageButton').hidden=!a||a.color||a.regions.length>0;
  $('viewLegend').hidden=!res||!['heat','overlay'].includes(state.view);
}
function renderAll(){
  const a=current();renderAssets();renderResults();renderInspector();renderLogs();
  $('currentName').textContent=a?.name??'未选择图像';$('imageKind').textContent=a?.color?'RGB':'IR';
  $('dimensionsLabel').textContent=a?`${a.width} × ${a.height} px`:'—';$('assetSize').textContent=a?`${(a.bytes/1024).toFixed(1)} KB`:'';
  $('emptyState').hidden=!!a;$$('[data-view]').forEach(b=>b.classList.toggle('active',b.dataset.view===state.view));
  $$('[data-tool]').forEach(b=>b.classList.toggle('active',b.dataset.tool===state.tool));
  $('compareButton').classList.toggle('active',state.compare);viewport.style.cursor=state.tool==='crop'?'crosshair':state.tool==='pan'?'grab':'default';draw();
}
function fit(){state.zoom=1;state.pan={x:0,y:0};draw();}
function setTool(tool){state.tool=tool;renderAll();}
function newRegion(a,rect){const n=Math.max(0,...a.regions.map(r=>parseInt(r.id.slice(2),10)||0))+1;return {id:`M-${String(n).padStart(3,'0')}`,...rect,result:null};}
function wholeImage(){const a=current();if(!a)return;a.regions=[newRegion(a,{x:0,y:0,w:a.width,h:a.height})];selectRegion(a.regions[0].id);renderAll();}
function classify(pixels){return new Promise((resolve,reject)=>{const id=++requestId;pending.set(id,{resolve,reject});worker.postMessage({type:'infer',id,pixels},[pixels.buffer]);});}
function cropPixels(a,r){
  const x=Math.max(0,Math.round(r.x)),y=Math.max(0,Math.round(r.y)),w=Math.min(a.width-x,Math.max(2,Math.round(r.w))),h=Math.min(a.height-y,Math.max(2,Math.round(r.h)));
  const pixels=new Uint8Array(w*h);
  for(let j=0;j<h;j++)pixels.set(a.gray.subarray((y+j)*a.width+x,(y+j)*a.width+x+w),j*w);
  return {pixels,w,h};
}
async function run(all=false){
  if(state.busy){state.cancel=true;return;}
  if(!state.ready)return toast('模型尚未就绪');
  const assets=all?state.assets:[current()];
  const jobs=assets.filter(Boolean).filter(a=>!a.color).flatMap(a=>(all?a.regions:[a.regions.find(r=>r.id===state.selected)]).filter(Boolean).map(r=>({a,r})));
  if(!jobs.length)return toast('先选择一个灰度红外组件区域');
  state.busy=true;state.cancel=false;renderInspector();let completed=0;
  try{
    for(const {a,r} of jobs){
      if(state.cancel)break;
      status(`正在分析 ${a.name} / ${r.id} · ${completed+1}/${jobs.length}`);
      const {pixels,w,h}=cropPixels(a,r);let lo=255,hi=0;for(const v of pixels){lo=Math.min(lo,v);hi=Math.max(hi,v);}const span=hi-lo;
      if(span<3){log(`${a.name} / ${r.id}：灰度变化不足，未生成分类结果`);continue;}
      const result=await classify(toPortrait(pixels,w,h));
      r.result=result;r.heatCanvas=null;completed++;
      log(`${a.name} / ${r.id} · ${names[result.predicted]} · 异常 ${result.score.toFixed(3)}`);
      renderAssets();renderResults();renderInspector();draw();
    }
    status(state.cancel?`分析已停止 · ${completed} 个组件已完成`:`分析完成 · ${completed} 个组件 · 结果保留在本地`);
    if(all)toast(`已完成 ${completed} 个组件的本地分析`);
  }catch(error){toast(error.message);log('分析失败：'+error.message);status('分析未完成');}
  finally{state.busy=false;state.cancel=false;renderInspector();}
}
function makeHeat(r,mode){
  if(r.heatCanvas?.mode===mode)return r.heatCanvas.canvas;
  const landscape=r.w>r.h,values=landscape?mapLandscape(r.result.cam):r.result.cam;
  const c=document.createElement('canvas');c.width=landscape?40:24;c.height=landscape?24:40;
  const cctx=c.getContext('2d'),id=cctx.createImageData(c.width,c.height);
  for(let i=0;i<values.length;i++){const rgb=heatColor(values[i]);id.data.set([...rgb,mode==='heat'?255:Math.round(255*state.opacity*(.2+.8*values[i]))],i*4);}
  cctx.putImageData(id,0,0);r.heatCanvas={mode,canvas:c};return c;
}
function makeEdges(a){
  if(a.edges)return a.edges;
  const field=sobel(a.gray,a.width,a.height),c=document.createElement('canvas');c.width=a.width;c.height=a.height;
  const context=c.getContext('2d'),data=context.createImageData(c.width,c.height);
  for(let i=0;i<field.length;i++){const v=Math.round(Math.pow(field[i],.55)*255);data.data.set([v,v,v,255],i*4);}
  context.putImageData(data,0,0);a.edges=c;return c;
}
function draw(){if(frame)cancelAnimationFrame(frame);frame=requestAnimationFrame(paint);}
function paint(){
  frame=0;const w=viewport.clientWidth,h=viewport.clientHeight,dpr=Math.min(2,devicePixelRatio||1);
  if(!w||!h)return;
  if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);}
  ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);ctx.fillStyle='#25272a';ctx.fillRect(0,0,w,h);
  ctx.strokeStyle='#303236';ctx.lineWidth=.6;ctx.beginPath();
  for(let x=w/2%32;x<w;x+=32){ctx.moveTo(x,0);ctx.lineTo(x,h);}for(let y=h/2%32;y<h;y+=32){ctx.moveTo(0,y);ctx.lineTo(w,y);}ctx.stroke();
  ctx.strokeStyle='#3b3d42';ctx.lineWidth=.8;ctx.beginPath();ctx.moveTo(w/2,0);ctx.lineTo(w/2,h);ctx.moveTo(0,h/2);ctx.lineTo(w,h/2);ctx.stroke();
  const a=current();if(!a)return;
  const s=Math.min((w-135)/a.width,(h-110)/a.height)*state.zoom;
  const x=(w-a.width*s)/2+state.pan.x,y=(h-a.height*s)/2+state.pan.y;transform={x,y,s};
  ctx.shadowColor='#0008';ctx.shadowBlur=18;ctx.fillStyle='#1a1b1e';ctx.fillRect(x-1,y-1,a.width*s+2,a.height*s+2);ctx.shadowBlur=0;
  ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
  ctx.drawImage(a.canvas,x,y,a.width*s,a.height*s);
  function analysis(){
    if(state.view==='edge'){ctx.drawImage(makeEdges(a),x,y,a.width*s,a.height*s);return;}
    if(state.view==='heat'){ctx.fillStyle='#11172bcc';ctx.fillRect(x,y,a.width*s,a.height*s);}
    if(['overlay','heat'].includes(state.view))for(const r of a.regions){
      if(r.result)ctx.drawImage(makeHeat(r,state.view),x+r.x*s,y+r.y*s,r.w*s,r.h*s);
    }
  }
  if(state.compare&&state.view!=='original'){
    ctx.save();ctx.beginPath();ctx.rect(w*state.split,0,w*(1-state.split),h);ctx.clip();analysis();ctx.restore();
    const sx=w*state.split;ctx.strokeStyle='#e8bd87';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(sx,0);ctx.lineTo(sx,h);ctx.stroke();
    ctx.fillStyle='#d7ad7f';ctx.fillRect(sx-12,h/2-15,24,30);ctx.fillStyle='#292724';ctx.font='14px monospace';ctx.fillText('↔',sx-7,h/2+5);
  }else analysis();
  if(state.bounds)for(const r of a.regions){
    const selected=r.id===state.selected,flag=review(r.result);
    ctx.strokeStyle=selected?'#f4b371':flag?'#d8a082':'#b0c6bb';ctx.lineWidth=selected?1.4:.8;
    const rx=x+r.x*s,ry=y+r.y*s,rw=r.w*s,rh=r.h*s;ctx.strokeRect(rx,ry,rw,rh);
    if(selected){ctx.lineWidth=3;const t=Math.min(12,rw/6,rh/6);ctx.beginPath();for(const [xx,yy,dx,dy] of [[rx,ry,1,1],[rx+rw,ry,-1,1],[rx,ry+rh,1,-1],[rx+rw,ry+rh,-1,-1]]){ctx.moveTo(xx+t*dx,yy);ctx.lineTo(xx,yy);ctx.lineTo(xx,yy+t*dy);}ctx.stroke();}
    if(rw>65&&rh>30){ctx.fillStyle=selected?'#e5a767':'#40494d';ctx.fillRect(rx,Math.max(0,ry-20),52,19);ctx.fillStyle=selected?'#272624':'#d4dde0';ctx.font='10px monospace';ctx.fillText(r.id,rx+5,Math.max(13,ry-6));}
  }
  if(drag?.type==='crop'){
    const r=drag.rect;ctx.strokeStyle='#f2b271';ctx.lineWidth=1;ctx.setLineDash([5,4]);ctx.strokeRect(x+r.x*s,y+r.y*s,r.w*s,r.h*s);ctx.setLineDash([]);
  }
  $('zoomReset').textContent=`${Math.round(state.zoom*100)}%`;
}
function fromPointer(e){const box=canvas.getBoundingClientRect();return {x:(e.clientX-box.left-transform.x)/transform.s,y:(e.clientY-box.top-transform.y)/transform.s,vx:e.clientX-box.left,vy:e.clientY-box.top};}
function clipRect(a,x,y,xx,yy){const x0=Math.max(0,Math.min(a.width,Math.min(x,xx))),y0=Math.max(0,Math.min(a.height,Math.min(y,yy)));return {x:x0,y:y0,w:Math.min(a.width,Math.max(x,xx))-x0,h:Math.min(a.height,Math.max(y,yy))-y0};}
canvas.addEventListener('pointerdown',e=>{
  if(!current())return;canvas.setPointerCapture(e.pointerId);const p=fromPointer(e),a=current();
  if(state.compare&&Math.abs(p.vx-viewport.clientWidth*state.split)<16){drag={type:'compare'};return;}
  if(state.tool==='pan'||e.button===1){drag={type:'pan',x:e.clientX,y:e.clientY,px:state.pan.x,py:state.pan.y};viewport.style.cursor='grabbing';return;}
  if(state.tool==='crop'){drag={type:'crop',start:p,rect:{x:p.x,y:p.y,w:0,h:0}};return;}
  const selected=[...a.regions].reverse().find(r=>p.x>=r.x&&p.y>=r.y&&p.x<=r.x+r.w&&p.y<=r.y+r.h);
  if(selected)selectRegion(selected.id);
});
canvas.addEventListener('pointermove',e=>{
  if(!current())return;
  const p=fromPointer(e),a=current();
  if(drag?.type==='compare'){state.split=Math.max(.07,Math.min(.93,p.vx/viewport.clientWidth));draw();}
  else if(drag?.type==='pan'){state.pan={x:drag.px+e.clientX-drag.x,y:drag.py+e.clientY-drag.y};draw();}
  else if(drag?.type==='crop'){drag.rect=clipRect(a,drag.start.x,drag.start.y,p.x,p.y);draw();}
  else if(!state.busy&&p.x>=0&&p.y>=0&&p.x<a.width&&p.y<a.height){const xx=Math.floor(p.x),yy=Math.floor(p.y);status(`X ${xx}   Y ${yy}   ·   灰度 ${a.gray[yy*a.width+xx]}   ·   ${region()?.id??'未选择组件'}`);}
});
canvas.addEventListener('pointerup',e=>{
  if(drag?.type==='crop'){
    const a=current(),r=drag.rect;
    if(r.w>=4&&r.h>=4){const box=newRegion(a,{x:Math.round(r.x),y:Math.round(r.y),w:Math.floor(r.w),h:Math.floor(r.h)});if(a.regions.length>=64)toast('单张图像最多 64 个组件');else{a.regions.push(box);state.selected=box.id;log(`已创建 ${box.id} · ${box.w}×${box.h}`);}}
  }
  drag=null;renderAll();
});
canvas.addEventListener('pointercancel',()=>{drag=null;draw();});
canvas.addEventListener('wheel',e=>{e.preventDefault();state.zoom=Math.max(.25,Math.min(8,state.zoom*Math.exp(-e.deltaY*.001)));draw();},{passive:false});
canvas.addEventListener('dblclick',fit);
new ResizeObserver(draw).observe(viewport);
async function imageAsset(blob,name,meta={}){
  const bitmap=await createImageBitmap(blob);
  if(bitmap.width*bitmap.height>30_000_000){bitmap.close();throw new Error(`${name} 超过 3000 万像素`);}
  const originalWidth=bitmap.width,originalHeight=bitmap.height;
  const scale=Math.min(1,2000/Math.max(bitmap.width,bitmap.height));
  const c=document.createElement('canvas');c.width=Math.max(1,Math.round(bitmap.width*scale));c.height=Math.max(1,Math.round(bitmap.height*scale));
  const cc=c.getContext('2d',{willReadFrequently:true});cc.drawImage(bitmap,0,0,c.width,c.height);bitmap.close();
  const image=cc.getImageData(0,0,c.width,c.height);let colored=0,count=0;
  for(let i=0;i<image.data.length;i+=4*Math.max(1,Math.floor(c.width*c.height/12000))){const r=image.data[i],g=image.data[i+1],b=image.data[i+2];if(Math.max(r,g,b)-Math.min(r,g,b)>18)colored++;count++;}
  const thumb=document.createElement('canvas');thumb.width=80;thumb.height=60;const tc=thumb.getContext('2d');tc.fillStyle='#1d1f22';tc.fillRect(0,0,80,60);const ts=Math.min(80/c.width,60/c.height);tc.drawImage(c,(80-c.width*ts)/2,(60-c.height*ts)/2,c.width*ts,c.height*ts);
  const a={id:uid(),name,canvas:c,gray:grayscale(image),width:c.width,height:c.height,originalWidth,originalHeight,bytes:blob.size,thumbnail:thumb.toDataURL('image/png'),color:colored/count>.1,detectedColor:colored/count>.1,regions:[],...meta};
  if(!a.color&&a.width<=320&&a.height<=320)a.regions=[newRegion(a,{x:0,y:0,w:a.width,h:a.height})];
  return a;
}
async function importFiles(files){
  const candidates=[...files];if(!candidates.length)return;
  let added=0,last=null;
  for(const file of candidates){
    if(state.assets.length>=24){toast('单次会话最多 24 张图像');break;}
    if(!/^image\/(png|jpeg|webp|bmp)$/.test(file.type)&&!/.+\.(png|jpe?g|webp|bmp)$/i.test(file.name)){toast('支持 PNG、JPEG、WEBP、BMP 图像');continue;}
    if(file.size>20*1024*1024){toast(`${file.name} 超过 20 MB`);continue;}
    try{status(`正在导入 ${file.name}`);const a=await imageAsset(file,file.name);state.assets.push(a);last=a;added++;log(`导入 ${a.name} · ${a.width}×${a.height}${a.color?' · 彩色预览':''}`);}catch(error){toast('图像解码失败：'+error.message);}
  }
  if(last)selectAsset(last.id);status(`已导入 ${added} 张图像 · 当前会话仅存于浏览器内存`);$('fileInput').value='';
}
async function loadExamples(){
  if(state.assets.some(a=>a.demo)){selectAsset(state.assets.find(a=>a.demo).id);toast('示例已在当前资产集合中');return;}
  try{
    const response=await fetch('./assets/samples.json');if(!response.ok)throw new Error('示例加载失败');const examples=await response.json();
    for(const sample of examples){
      if(state.assets.length>=24)break;
      const response=await fetch(sample.url);if(!response.ok)throw new Error('示例图像加载失败');
      state.assets.push(await imageAsset(await response.blob(),sample.name,{demo:true,sourceId:sample.id}));
    }
    selectAsset(state.assets.find(a=>a.demo).id);log('已载入 Raptor Maps 公开红外组件示例');status('示例已就绪 · 选择组件后可切换热图与边缘视图');
    const wait=setInterval(()=>{if(state.ready){clearInterval(wait);if(current()?.demo&&!region()?.result)run();}},100);setTimeout(()=>clearInterval(wait),15000);
  }catch(error){toast(error.message);renderAll();}
}
function grid(){
  const a=current();if(!a)return toast('请先导入图像');
  const cols=Math.max(1,Math.min(8,parseInt($('gridCols').value)||1)),rows=Math.max(1,Math.min(8,parseInt($('gridRows').value)||1)),gap=+$('gridGap').value/100;
  const ref=region()??{x:0,y:0,w:a.width,h:a.height};
  if(ref.w/cols<4||ref.h/rows<4)return toast('网格组件过小，请减少行列数');
  const regions=[];
  for(let y=0;y<rows;y++)for(let x=0;x<cols;x++)regions.push({id:`M-${String(regions.length+1).padStart(3,'0')}`,x:Math.round(ref.x+(x+gap/2)*ref.w/cols),y:Math.round(ref.y+(y+gap/2)*ref.h/rows),w:Math.floor(ref.w/cols*(1-gap)),h:Math.floor(ref.h/rows*(1-gap)),result:null});
  a.regions=regions;state.selected=regions[0].id;$('gridPopover').hidden=true;renderAll();log(`用户网格划分 · ${cols}列 × ${rows}行 · ${regions.length}个组件`);toast('网格已生成；请确认每个框内是一块组件');
}
function download(blob,name){const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),10000);}
function report(){return {project:'WES PV Inspector',version:'1.0.0',exportedAt:new Date().toISOString(),model:'wes-cnn-f32-v1',threshold:state.threshold,uncertainReview:state.uncertain,scope:'Grayscale infrared crop classification; regions are user supplied; Grad-CAM is relative evidence, not temperature or segmentation.',assets:state.assets.map(a=>({name:a.name,width:a.width,height:a.height,originalWidth:a.originalWidth,originalHeight:a.originalHeight,coordinateSpace:'working-image-pixels',sourceId:a.sourceId??null,inputType:a.color?'color-preview':'grayscale-infrared',regions:a.regions.map(r=>({id:r.id,box:{x:r.x,y:r.y,width:r.w,height:r.h},result:r.result?{class:names[r.result.predicted],probabilities:Object.fromEntries(names.map((n,i)=>[n,r.result.probabilities[i]])),anomalyScore:r.result.score,reviewFlag:review(r.result),inferenceMs:r.result.elapsed}:null}))}))};}
function exportData(type){
  const data=report();if(!data.assets.length)return toast('工作区为空');
  if(type==='json')download(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}),'wes-inspection.json');
  if(type==='csv'){
    const rows=[['image','module','class','anomaly_score','confidence','review','x','y','width','height']];
    for(const a of data.assets)for(const r of a.regions)rows.push([a.name,r.id,r.result?.class??'',r.result?.anomalyScore??'',r.result?Math.max(...Object.values(r.result.probabilities)):'',r.result?.reviewFlag??'',r.box.x,r.box.y,r.box.width,r.box.height]);
    const safe=value=>{let s=String(value);if(/^[=+\-@\t\r]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';};
    download(new Blob(['\ufeff'+rows.map(r=>r.map(safe).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}),'wes-components.csv');
  }
  if(type==='png'){if(!current())return;paint();canvas.toBlob(blob=>{if(blob)download(blob,'wes-inspection-view.png');},'image/png');}
  $('exportDialog').close();toast('已导出到下载目录');
}
function clearAssets(){if(!state.assets.length)return;if(!confirm('清空当前会话的图像和检测结果？'))return;state.cancel=true;state.assets=[];state.active=null;state.selected=null;renderAll();status('会话已清空');}
function removeRegion(){const a=current(),r=region();if(!a||!r)return;a.regions=a.regions.filter(x=>x!==r);state.selected=a.regions[0]?.id??null;renderAll();}
function closeMenus(){ $$('.dropdown').forEach(d=>d.hidden=true); }
for(const id of ['importButton','addButton','emptyImportButton','menuImport'])$(id).onclick=()=>{closeMenus();$('fileInput').click();};
$('fileInput').onchange=e=>importFiles(e.target.files);
$('assetSearch').oninput=renderAssets;
$('assetList').onclick=e=>{const remove=e.target.closest('[data-remove]');if(remove){const id=remove.dataset.remove;state.assets=state.assets.filter(a=>a.id!==id);if(state.active===id)selectAsset(state.assets[0]?.id??null);else renderAll();return;}const item=e.target.closest('[data-asset]');if(item)selectAsset(item.dataset.asset);};
$('assetList').onkeydown=e=>{if(e.key==='Enter'){const item=e.target.closest('[data-asset]');if(item)selectAsset(item.dataset.asset);}};
$('resultRows').onclick=e=>{const row=e.target.closest('[data-region]');if(row)selectRegion(row.dataset.region);};
$$('[data-view]').forEach(b=>b.onclick=()=>{state.view=b.dataset.view;renderAll();});
$$('[data-tool]').forEach(b=>b.onclick=()=>setTool(b.dataset.tool));
$('thresholdRange').oninput=e=>{state.threshold=+e.target.value/100;$('thresholdValue').textContent=state.threshold.toFixed(2);renderAll();};
$('opacityRange').oninput=e=>{state.opacity=+e.target.value/100;$('opacityValue').textContent=pct(state.opacity);for(const a of state.assets)for(const r of a.regions)r.heatCanvas=null;draw();};
$('showBounds').onchange=e=>{state.bounds=e.target.checked;draw();};
$('reviewUncertain').onchange=e=>{state.uncertain=e.target.checked;renderAll();};
$('inputType').onchange=e=>{const a=current();if(!a)return;if(e.target.value==='ir'&&a.detectedColor){e.target.value='color';toast('彩色输入不符合当前模型，请导入灰度红外组件图');}else{a.color=e.target.value==='color';renderAll();}};
$('runButton').onclick=()=>run();$('batchButton').onclick=()=>run(true);$('loadExamples').onclick=loadExamples;
$('wholeImageButton').onclick=wholeImage;$('deleteRegion').onclick=removeRegion;
$('gridButton').onclick=()=>{$('gridPopover').hidden=!$('gridPopover').hidden;};$('closeGrid').onclick=()=>$('gridPopover').hidden=true;$('applyGrid').onclick=grid;
$('gridGap').oninput=e=>$('gridGapValue').textContent=e.target.value+'%';
$('fitButton').onclick=fit;$('zoomReset').onclick=fit;$('zoomIn').onclick=()=>{state.zoom=Math.min(8,state.zoom*1.2);draw();};$('zoomOut').onclick=()=>{state.zoom=Math.max(.25,state.zoom/1.2);draw();};
function compare(){state.compare=!state.compare;if(state.view==='original')state.view='overlay';renderAll();}
$('compareButton').onclick=compare;
$$('[data-result-tab]').forEach(b=>b.onclick=()=>{state.tab=b.dataset.resultTab;$$('[data-result-tab]').forEach(x=>x.classList.toggle('active',x===b));$('historyList').hidden=state.tab!=='history';});
// Keep table and log visibility independent from the surrounding scroll container.
$$('[data-result-tab]').forEach(b=>b.addEventListener('click',()=>document.querySelector('.result-table').hidden=state.tab!=='regions'));
for(const id of ['aboutButton','privacyButton'])$(id).onclick=()=>$('aboutDialog').showModal();
for(const id of ['exportButton','menuExport'])$(id).onclick=()=>{closeMenus();$('exportDialog').showModal();};
$$('.close-dialog').forEach(b=>b.onclick=()=>b.closest('dialog').close());
$$('dialog').forEach(d=>d.addEventListener('click',e=>{if(e.target===d){const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close();}}));
$$('[data-export]').forEach(b=>b.onclick=()=>exportData(b.dataset.export));
$$('.menu-toggle').forEach(b=>b.onclick=e=>{e.stopPropagation();const d=$(b.dataset.menu),was=d.hidden;closeMenus();d.hidden=!was;});
document.addEventListener('click',e=>{if(!e.target.closest('.menu-wrap'))closeMenus();});
$('menuFit').onclick=()=>{closeMenus();fit();};$('menuCompare').onclick=()=>{closeMenus();compare();};$('menuClear').onclick=()=>{closeMenus();clearAssets();};
$('menuFullscreen').onclick=()=>{closeMenus();if(!document.fullscreenElement)document.documentElement.requestFullscreen?.().catch(()=>toast('浏览器未允许全屏'));else document.exitFullscreen?.();};
document.addEventListener('keydown',e=>{
  if(e.target.matches('input,select,textarea')||$$('dialog').some(d=>d.open))return;
  if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='o'){e.preventDefault();$('fileInput').click();return;}
  if(e.metaKey||e.ctrlKey||e.altKey)return;
  if(e.code==='Space'){e.preventDefault();run();}else if(e.key.toLowerCase()==='r')setTool('crop');else if(e.key.toLowerCase()==='v')setTool('select');else if(e.key.toLowerCase()==='h')setTool('pan');else if(e.key.toLowerCase()==='f')fit();else if(e.key.toLowerCase()==='c')compare();else if(e.key==='Delete'||e.key==='Backspace'){e.preventDefault();removeRegion();}else if(e.key==='Escape'){$('gridPopover').hidden=true;setTool('select');}
});
document.addEventListener('dragenter',e=>{if(e.dataTransfer?.types.includes('Files')){e.preventDefault();dragDepth++;$('dropOverlay').hidden=false;}});
document.addEventListener('dragleave',e=>{if(e.dataTransfer?.types.includes('Files')){dragDepth--;if(dragDepth<=0)$('dropOverlay').hidden=true;}});
document.addEventListener('dragover',e=>{if(e.dataTransfer?.types.includes('Files'))e.preventDefault();});
document.addEventListener('drop',e=>{e.preventDefault();dragDepth=0;$('dropOverlay').hidden=true;if(e.dataTransfer?.files.length)importFiles(e.dataTransfer.files);});
renderAll();loadExamples();
