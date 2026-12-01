import {InspectorModel} from './inference.js';
let model;
onmessage=async({data})=>{
  try{
    if(!model)model=await InspectorModel.load();
    if(data.type==='load'){postMessage({type:'ready'});return;}
    const result=model.infer(data.pixels);
    postMessage({type:'result',id:data.id,result},[result.cam.buffer]);
  }catch(error){postMessage({type:'error',id:data.id,error:error.message});}
};
