"""Add citation display to a private Map source without replacing sibling work."""
from pathlib import Path
import importlib.util,argparse,json
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('citation_methods',HERE.parents[1]/'compose-journal-browser.py');J=importlib.util.module_from_spec(s);s.loader.exec_module(J)
def compose(base):
 if 'private var scSources' in base:raise ValueError('Already composed')
 before=J.methods(base,r'\w+',None);edits={}
 def edit(name,old,new):
  body=edits.get(name,before[name])
  if body.count(old)!=1:raise ValueError('Exact citation seam '+name)
  edits[name]=body.replace(old,new,1)
 edit('wjReceiveDetails','if(result.applied === true) wpRequestFailed=false;','if(result.applied === true) {wpRequestFailed=false;scAccept(envelope);}')
 for name in ['wjCancelDetail','wmBind','wmClose']:
  body=before[name];at=body.index('{');edits[name]=body[:at+1]+'scReset();'+body[at+1:]
 edit('wpDraw','info=wmInfo(info);','info=scInfo(wmInfo(info));')
 edit('wpDraw','            cfDraw();','            scDraw();\n            cfDraw();')
 edit('wpBackClick','            if(!wpOpen) return;','            if(!wpOpen) return;\n            if(scBack())return;')
 edit('wpHandleInput','            if(piHandleInput(event))return true;','            if(scHandleInput(event))return true;\n            if(piHandleInput(event))return true;')
 edit('cfActions','            var all:Array=[];','            var all:Array=[];\n            if(scView!=null)return [{key:"sourceBack",button:scButton,label:"citationBack"}];')
 edit('cfActions','            var visible:Array=[];','            if(scAvailable())all.push({key:"source",button:scButton,label:"citationSource"});\n            var visible:Array=[];')
 edit('cfActivate','            if(key=="known")','            if(key=="source")scOpen(true);\n            else if(key=="sourceBack")scBack();\n            else if(key=="known")')
 result=base
 for name,body in edits.items():result=result.replace(before[name],body,1)
 needle='        private var piPreview:'
 if result.count(needle)!=1:raise ValueError('Exact private fragment seam')
 result=result.replace(needle,(HERE/'PlannerSourceCitation.as.inc').read_text()+'\n'+needle,1)
 after=J.methods(result,r'\w+',None)
 assert all(after[n]==v for n,v in before.items() if n not in edits)
 return result,sorted(edits)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();text,changed=compose(a.source.read_text());a.output.parent.mkdir(parents=True,exist_ok=True)
 with a.output.open('x')as f:f.write(text)
 print(json.dumps({'changedMethods':changed,'output':str(a.output),'nativeVerified':False,'producerMapped':False}))

def native_details(base):
 def once(old,new):
  nonlocal base
  if base.count(old)!=1:raise ValueError('Exact native citation seam')
  base=base.replace(old,new,1)
 once('var descriptionRead, placed, tracked, focusSubmitted, requestAccepted : bool;', 'var descriptionRead, placed, tracked, focusSubmitted, requestAccepted, citationSubject : bool;')
 # One load follows revealed quest/objective validation. The existing final
 # session, tag, parent, statuses, descriptions and request checks follow it.
 once('        if (reason == "" && (!theGame || theGame.GetJournalManager() != journal))', '        if (reason == "") citationSubject = TravelerCitationSubjectMatches(selectedQuest);\n        if (reason == "" && (!theGame || theGame.GetJournalManager() != journal))')
 once('            envelope.SetMemberFlashBool("tracked", tracked);','            envelope.SetMemberFlashBool("tracked", tracked);\n            if (citationSubject && TravelerJournalBrowserRequestCurrent(requestId, context)) TravelerCitationPublish(envelope);')
 return base
