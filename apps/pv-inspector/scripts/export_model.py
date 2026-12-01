"""Export the trusted project checkpoint to portable JSON without importing Torch.

Only the named tensor reconstruction/storage types are allowed by the reader.
No general pickle global can be imported or called.
"""
from pathlib import Path
from zipfile import ZipFile
from collections import OrderedDict
from io import BytesIO
import argparse,json,pickle,struct,hashlib

class Tensor:
 def __init__(self,storage,offset,shape,stride,*args):
  self.storage,self.offset,self.shape,self.stride=storage,offset,shape,stride
class Storage:
 def __init__(self,dtype):self.dtype=dtype
class Reader(pickle.Unpickler):
 def find_class(self,module,name):
  if (module,name)==('collections','OrderedDict'):return OrderedDict
  if module=='torch._utils' and name=='_rebuild_tensor_v2':return Tensor
  if module=='torch' and name in ('FloatStorage','LongStorage'):return Storage(name)
  raise pickle.UnpicklingError(f'Unsupported checkpoint type: {module}.{name}')
 def persistent_load(self,ident):return ident

def main():
 p=argparse.ArgumentParser();p.add_argument('--checkpoint',type=Path,required=True);p.add_argument('--metrics',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
 a=p.parse_args();meta=json.loads(a.metrics.read_text());tensors={}
 with ZipFile(a.checkpoint) as z:
  key=next(n for n in z.namelist() if n.endswith('/data.pkl'));prefix=key.removesuffix('data.pkl')
  state=Reader(BytesIO(z.read(key))).load()
  for name,t in state.items():
   if name.endswith('num_batches_tracked'):continue
   raw=z.read(prefix+'data/'+t.storage[2]);dtype=t.storage[1].dtype
   values=list(struct.unpack('<'+('f' if dtype=='FloatStorage' else 'q')*(len(raw)//(4 if dtype=='FloatStorage' else 8)),raw))
   count=1
   for n in t.shape:count*=n
   assert t.offset==0 and len(values)==count
   tensors[name]={'shape':list(t.shape),'data':values}
 out={'format':'wes-cnn-f32-v1','checkpoint_sha256':hashlib.sha256(a.checkpoint.read_bytes()).hexdigest(),'classes':meta['classes'],'normalisation':meta['normalisation'],'threshold':meta['screen']['threshold'],'batchnorm_epsilon':1e-5,'tensors':tensors}
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(out,separators=(',',':')))
 print('Exported',len(tensors),'tensors to',a.output)
if __name__=='__main__':main()
