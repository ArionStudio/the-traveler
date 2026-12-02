import importlib.util,struct,json
spec=importlib.util.spec_from_file_location('p','/home/user/projects/private/the-traveler/mod-development/native-ui-probe/verify-ui-assets.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
path='/tmp/witcher-audit/planner-details-v10/backup/panel_worldmap.swf';header,tags=m.parse(path)
names={}
for code,p in tags:
 if code==76:
  count=struct.unpack_from('<H',p)[0];q=2
  for _ in range(count):
   ident=struct.unpack_from('<H',p,q)[0];q+=2;end=p.index(0,q);names[ident]=p[q:end].decode();q=end+1
class Bits:
 def __init__(self,b,p):self.b=b;self.bit=p*8
 def read(self,n):
  r=0
  for _ in range(n):r=(r<<1)|((self.b[self.bit//8]>>(7-self.bit%8))&1);self.bit+=1
  return r
 def skipmatrix(self):
  if self.read(1):self.read(2*self.read(5))
  if self.read(1):self.read(2*self.read(5))
  self.read(2*self.read(5));return (self.bit+7)//8
 def skipcx(self):
  add=self.read(1);mult=self.read(1);n=self.read(4);self.read(4*n*(add+mult));return (self.bit+7)//8
def stream(b,p=0):
 while p<len(b):
  h=struct.unpack_from('<H',b,p)[0];p+=2;code,size=h>>6,h&63
  if size==63:size=struct.unpack_from('<I',b,p)[0];p+=4
  assert p+size<=len(b);yield code,b[p:p+size];p+=size
  if code==0:return

def place(code,p):
 flags=p[0];flags2=p[1] if code==70 else 0;q=2 if code==70 else 1
 depth=struct.unpack_from('<H',p,q)[0];q+=2;out={'depth':depth,'move':bool(flags&1),'flags':flags,'flags2':flags2}
 if flags2&8 or (flags2&16 and flags&2):end=p.index(0,q);out['class_name']=p[q:end].decode();q=end+1
 if flags&2:ident=struct.unpack_from('<H',p,q)[0];q+=2;out['character_id']=ident;out['character_class']=names.get(ident)
 if flags&4:q=Bits(p,q).skipmatrix()
 if flags&8:q=Bits(p,q).skipcx()
 if flags&16:q+=2
 if flags&32:end=p.index(0,q);out['instance_name']=p[q:end].decode();q=end+1
 if flags&64:out['clip_depth']=struct.unpack_from('<H',p,q)[0];q+=2
 return out
result=[]
for code,p in tags:
 if code!=39:continue
 ident,frames=struct.unpack_from('<HH',p)
 if ident not in [702,692,690,674,672]:continue
 frame=1;placements=[]
 for c,v in stream(p,4):
  if c in [26,70]:out=place(c,v);out['frame']=frame;out['tag']=c;placements.append(out)
  elif c==1:frame+=1
  elif c in [5,28]:placements.append({'remove_tag':c,'frame':frame,'raw':v.hex()})
 result.append({'character_id':ident,'class':names.get(ident),'frames':frames,'placements':placements})
print(json.dumps(result,indent=2))
