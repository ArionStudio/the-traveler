#!/usr/bin/env python3
"""Private read-only Library panels. Preserve stock renderer and input handlers."""
import argparse,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
s=importlib.util.spec_from_file_location('library_readable_methods',ROOT/'compose-journal-browser.py');J=importlib.util.module_from_spec(s);s.loader.exec_module(J)
def once(text,old,new):
    if text.count(old)!=1:raise ValueError('One exact menu seam required '+old[:60])
    return text.replace(old,new,1)
def compose(base):
    if 'function lhFit' in base:raise ValueError('Already composed')
    before=J.methods(base,r'\w+',None);changed={}
    def edit(name,old,new):changed[name]=once(changed.get(name,before[name]),old,new)
    edit('lbNode','var node:Object=mgNode("library."+id,lbPlain(label),children);',
         'var titles:Object={grouping:"about_groups", "plan.scope":"about_plans", "run_copy.scope":"about_settings", "branch.confirm.help":"about_action", "run_copy.confirm.help":"about_action", "run_copy.capture.help":"about_action", history:"about_groups"};\n            var display:String=titles.hasOwnProperty(id)?lhText(titles[id]):label;\n            var node:Object=mgNode("library."+id,lbPlain(lhFit(display)),children);node.libraryFullLabel=label;\n            if(titles.hasOwnProperty(id))node.libraryAction="help";\n            else if(children!=null && (children.length==0 || children[0].libraryAction!=="help") && lhFit(label)!==label)children.unshift(lhHelp(id,lhText("full_text"),label));')
    edit('lbCancel','teClose();','lhClose();teClose();')
    edit('lbFrame','var cancels:Array=lbCancels;','lhFrame();\n            var cancels:Array=lbCancels;')
    edit('lbSelect','if(data.inert===true || lbPending!=null)return true;',
         'if((data.inert===true && data.libraryAction!=="help") || lbPending!=null)return true;')
    edit('lbSelect','if(data===lbEntry)',
         'if(data.libraryAction=="help"){lhOpen(data);return true;}\n            if(data.libraryAction=="help_scroll"){if(data.libraryRead===lbRead && data.libraryHead===lbHead && data.libraryHelpView===lhView)lhScroll(int(data.libraryScroll));return true;}\n            if(data.libraryAction=="help_back"){lhBack(data);return true;}\n            if(data===lbEntry)')
    edit('lbDetail','var result:Array=[];var fields:Array=',
         'var result:Array=[lhHelp("save_details",lhText("save_details"),lbDraft.title+"\\n"+lbDraft.displayName)];var fields:Array=')
    edit('lbDetail','result.push(lbNode("field."+field,lbText(field)+": "+(value.length>80?value.substr(0,80)+"…":value),children));',
         'children.unshift(lhHelp("field."+field,lhText("full_text"),lbText(field)+": "+value));\n                result.push(lbNode("field."+field,lbText(field)+": "+(value.length>80?value.substr(0,80)+"…":value),children));')
    result=base
    for name,text in changed.items():result=once(result,before[name],text)
    result=once(result,'        private function lbNode(', (HERE/'PlannerLibraryReadability.as.inc').read_text()+'\n        private function lbNode(')
    after=J.methods(result,r'\w+',None)
    assert all(after[n]==text for n,text in before.items()if n not in changed)
    return result,sorted(changed)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if a.out.exists():raise ValueError('New output required')
    text,changes=compose(a.base.read_text());a.out.write_text(text);print(changes)
