from pathlib import Path
import re
p=Path(__file__).resolve().parent;root=p.parent
s=(root/'planner-details-v18/MapMenu.as').read_text().replace('[WP18]','[WP20]')
start=s.index('                    // Keep title and feedback fixed')
context=s.index('                    // Mission context is native journal prose',start)
end=s.index('\n                }\n            }\n            if(wpRequestFailed',context)
headers=s[start:context]
body=s[context:end]
# Preserve statements and markup; only move into two separately compiled methods.
headers='\n'.join(line[8:] if line.startswith('        ') else line for line in headers.splitlines()).rstrip()
body='\n'.join(line[8:] if line.startswith('        ') else line for line in body.splitlines()).rstrip()
body=body.replace('            info = wpQuest.description', '            var info:String = wpQuest.description',1)
replacement='''                    offset = wpDrawDetailHeaders(selected,offset);
                    info = wpDrawDetailContext(selected);'''
s=s[:start]+replacement+s[end:]
helpers='''        private function wpDrawDetailHeaders(selected:Object,offset:Number):Number
        {
            trace("[WP20] detail headers entry");
'''+headers+'''
            trace("[WP20] detail headers exit");
            return offset;
        }

        private function wpDrawDetailContext(selected:Object):String
        {
            trace("[WP20] detail context entry");
'''+body+'''
            trace("[WP20] detail context exit");
            return info;
        }

'''
s=s.replace('        private function wpConfirm():void\n',helpers+'        private function wpConfirm():void\n',1)
(p/'MapMenu.as').write_text(s)
t=(root/'planner-details-v18/test-projection.py').read_text()
t=t.replace("'wpConfirm','wpFocusSelected'","'wpConfirm','wpDrawDetailHeaders','wpDrawDetailContext','wpFocusSelected'")
extra=r'''
test('detail helpers preserve native row coordinates status feedback and context order',()=>{
 const goals=[objective(1,'completed'),objective(2),objective(3,'failed')];wpReceiveSnapshot(snapshot(1,goals,'Mission prose','Mission title'));wpDetails=true;wpFocusMessage='focusShown';wpRequestFailed=true;
 const target=wpData[0];const end=wpDrawDetailHeaders(target,30);
 assert.equal(wpRows[0].y,30);assert.equal(wpRows[0].text,'Objective 2');assert.equal(wpRows[1].y,wpRows[0].y+wpRows[0].mcBackground.height+4);assert.equal(wpRows[2].y,wpRows[1].y+wpRows[1].mcBackground.height+6);assert.equal(end,wpRows[2].y+wpRows[2].mcBackground.height+6);
 assert.ok(wpRows[1].text.includes('PL:the_traveler_planner_focusShown'));assert.ok(wpRows[1].text.includes('PL:the_traveler_planner_scriptUnavailable'));
 const context=wpDrawDetailContext(target);assert.equal(context,'Mission prose<br><br>· Objective 1 · PL:the_traveler_planner_completed<br><br>· Objective 3 · PL:the_traveler_planner_failed');
});
test('compact preview never enters newly separated detail methods',()=>{
 const h=wpDrawDetailHeaders,c=wpDrawDetailContext;wpDrawDetailHeaders=wpDrawDetailContext=function(){throw new Error('Detail helper invoked from list');};
 try{wpReceiveSnapshot(snapshot(1,[objective(1)],'Native mission prose'));wpDetails=false;wpDraw();assert.ok(wpInfo.text.includes('Native mission prose'));}finally{wpDrawDetailHeaders=h;wpDrawDetailContext=c;}
});
'''
t=t.replace('if(failures.length){',extra+'if(failures.length){').replace("'of 43'","'of 45'").replace("'43 checks passed'","'45 checks passed'")
(p/'test-projection.py').write_text(t)
(p/'build_private.py').write_text((root/'planner-details-v18/build_private.py').read_text())
print('Private v20 detail graph split prepared')
