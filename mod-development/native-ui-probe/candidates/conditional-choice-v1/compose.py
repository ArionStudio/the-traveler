"""Compose the conditional-choice contract over an existing reviewed map."""
from pathlib import Path
import importlib.util
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('choice_methods',HERE.parents[1]/'compose-journal-browser.py');J=importlib.util.module_from_spec(s);s.loader.exec_module(J)
def compose(base):
 if 'private var ccSerial' in base:raise ValueError('Already composed')
 before=J.methods(base,r'\w+',None);edits={}
 def edit(name,old,new):
  body=edits.get(name,before[name])
  if body.count(old)!=1:raise ValueError('Exact choice seam '+name)
  edits[name]=body.replace(old,new,1)
 for name in ['wmBind','wmClose','rpCancel']:
  body=before[name];at=body.index('{');edits[name]=body[:at+1]+('ccReset(true);'if name!='rpCancel'else'ccReset();')+body[at+1:]
 edit('rpReceive','            rpProjection=projection;', '''            // No production native branch-mapping producer is verified yet.
            // Do not accept raw catalogue rules or arbitrary policy extra fields.
            var choiceProjection:Object=ccAccept(projection,null);
            if(!rpCurrent(pending)) {if(rpPending===pending)rpCancel();return;}
            if(choiceProjection.applied===true)projection=choiceProjection;
            rpProjection=projection;''')
 edit('jpConsumeProjection','jpPlanner.plan(projection,null,null,options', 'jpPlanner.plan(ccJourney(projection),null,null,options')
 edit('jpConsumeProjection','            jpResult=result;', '''            if(ccState!=null && ccState.live===projection)ccState.options=options;
            result.routeRows=result.rows;result.choiceRows=ccPlanned(projection).rows;if(projection.mode=="manual")result.rows=result.choiceRows;
            result.choiceCoverage=projection.choiceCoverage!=null?projection.choiceCoverage:"unavailable";
            result.choicePlanDoesNotUnlockNativeState=true;
            jpResult=result;''')
 edit('dfCheckpointObserved','            if(changed ||', '            if(ccState!=null && (changed || ccState.loadSerial!==load || ccState.checkpointRevision!==revision))ccReset();\n            if(changed ||')
 edit('dfGuide','projection:projection,','projection:ccGuidance(projection),')
 edit('dfGuide','            return result;', '            if(result.destination!=null)result.destination.orderIndex=ccPair(projection.rows,result.destination.questId,result.destination.id);\n            return result;')
 result=base
 for name,body in edits.items():result=result.replace(before[name],body,1)
 needle='        private var scSources:'
 if result.count(needle)!=1:raise ValueError('Exact choice fragment seam')
 result=result.replace(needle,(HERE/'PlannerConditionalChoices.as.inc').read_text()+'\n'+needle,1)
 return result,sorted(edits)
