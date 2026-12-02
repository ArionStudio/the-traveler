from pathlib import Path
import importlib.util
ROOT=Path('/home/user/projects/private/the-traveler/mod-development/native-ui-probe')
s=importlib.util.spec_from_file_location('small_ui_methods',ROOT/'compose-journal-browser.py');J=importlib.util.module_from_spec(s);s.loader.exec_module(J)
def compose(source):
 before=J.methods(source,r'\w+',None);edits={}
 old='            var box:Rectangle=button.getBounds(wpPanel);'
 new='''            // Plain actions reuse a native row whose hidden children retain bounds.
            // Measure its visible button background in the same panel coordinates.
            var boundsTarget:MovieClip=button["ndPlainAction"]===true?button["mcBackground"] as MovieClip:button;
            if(boundsTarget==null || !boundsTarget.visible) {cfInvalidate();return;}
            var box:Rectangle=boundsTarget.getBounds(wpPanel);'''
 assert before['cfDraw'].count(old)==1;edits['cfDraw']=before['cfDraw'].replace(old,new)
 old='if(rows.length==0)return result+"<br><br>"+wmEscape(cpText("unavailable"));'
 new='if(rows.length==0)return view.message=="unavailable"?result:result+"<br><br>"+wmEscape(cpText("unavailable"));'
 assert before['cpInfo'].count(old)==1;edits['cpInfo']=before['cpInfo'].replace(old,new)
 for n,body in edits.items():source=source.replace(before[n],body,1)
 after=J.methods(source,r'\w+',None);assert set(before)==set(after)
 assert [n for n in before if before[n]!=after[n]]==['cfDraw','cpInfo']
 return source
