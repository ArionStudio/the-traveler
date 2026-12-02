"""Add an offline QR only for the exact currently visible reviewed source."""
from pathlib import Path
import importlib.util,json,hashlib
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('qr_methods',HERE.parents[1]/'compose-journal-browser.py');J=importlib.util.module_from_spec(s);s.loader.exec_module(J)
MATRIX=Path('/mnt/data/user/agent-state/the-traveler/citation-qr-20261010-v1/matrix.json')
PIN='1ba4a20fdfc218644c486cdce5046c466e544f7d1e6e15d25cb64c57256b2fe5'
def fragment():
 if hashlib.sha256(MATRIX.read_bytes()).hexdigest()!=PIN:raise ValueError('Reviewed QR matrix changed')
 matrix=json.loads(MATRIX.read_text())
 return (HERE/'PlannerCitationQR.as.inc').read_text().replace('/*QR_ROWS*/',','.join(json.dumps(x) for x in matrix['rows']))
def compose(base):
 if 'private var qrClip' in base:raise ValueError('Already composed')
 before=J.methods(base,r'\w+',None);edits={}
 def edit(n,a,b):
  body=edits.get(n,before[n])
  if body.count(a)!=1:raise ValueError('Exact QR seam '+n)
  edits[n]=body.replace(a,b,1)
 edit('scReset','{scSerial++;','{qrHide();scSerial++;')
 edit('wpSetText','            tf.width = width - 32;','            var qrView:Object=scView;var qrSerial:int=scSerial;\n            var citationQR:Boolean = row===wpInfo && qrCurrent();\n            if(qrView!==scView || qrSerial!==scSerial)return;\n            tf.width = width - 32 - (citationQR ? 139 : 0);')
 edit('wpSetText','            tf.height = Math.min(tf.textHeight+6,heightCap);','            tf.height = Math.min(tf.textHeight+6,heightCap);\n            if(citationQR)tf.height=Math.max(123,tf.height);')
 edit('wpDraw','            scDraw();','            scDraw();\n            qrDraw();')
 result=base
 for n,body in edits.items():result=result.replace(before[n],body,1)
 needle='        private var scSources:'
 if result.count(needle)!=1:raise ValueError('Exact Map QR fragment seam')
 result=result.replace(needle,fragment()+'\n'+needle,1)
 return result,sorted(edits)
