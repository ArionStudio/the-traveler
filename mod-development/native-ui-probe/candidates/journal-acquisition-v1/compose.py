#!/usr/bin/env python3
"""Compose acquired-objective review into the verified insertion candidate."""
import importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
spec=importlib.util.spec_from_file_location('qa_journal',ROOT/'compose-journal-browser.py');J=importlib.util.module_from_spec(spec);spec.loader.exec_module(J)
def once(text,old,new):
 if text.count(old)!=1:raise ValueError('One exact acquisition seam required: '+old[:100])
 return text.replace(old,new)
def compose(base):
 if 'qaPairs' in base:raise ValueError('Acquisition already composed')
 before=J.methods(base,r'\w+',None);changed={}
 def edit(name,old,new):changed[name]=once(changed.get(name,before[name]),old,new)
 for name in ['wmBind','wmClose']:
  edit(name,'\n        {','\n        {\n            qaClear();')
 edit('wmCatalogueStart','if(result.applied===true) {','if(result.applied===true) { qaClear();')
 edit('wmCatalogueReceive','            wmCatalogueIndex=index;','            wmCatalogueIndex=index;\n            qaAccept(envelope);')
 edit('wmDraw','            piDraw();','            piDraw();\n            qaDraw();')
 edit('wmInfo','return piInfo(rcInfo(dfInfo(ndInfo(info))));','return piInfo(qaInfo(rcInfo(dfInfo(ndInfo(info)))));')
 edit('cfActions','{key:"insertion",button:piButton,label:"insertionOffer"}', '{key:"acquisitions",button:qaButton,label:"acquisitionReview"},{key:"insertion",button:piButton,label:"insertionOffer"}')
 edit('cfActivate','            else if(key=="insertion")','            else if(key=="acquisitions")qaReview();\n            else if(key=="insertion")')
 result=base
 for name,text in changed.items():result=once(result,before[name],text)
 result=once(result,'        private var piPreview:',(HERE/'PlannerAcquisitions.as.inc').read_text()+'\n        private var piPreview:')
 after=J.methods(result,r'\w+',None)
 assert all(after[name]==text for name,text in before.items() if name not in changed)
 return result,sorted(changed)
def catalogue(base):
 return once(base,'        snapshot.SetMemberFlashBool("complete", reason == "");','        TravelerAcquisitionPublish(snapshot);\n        snapshot.SetMemberFlashBool("complete", reason == "");')
