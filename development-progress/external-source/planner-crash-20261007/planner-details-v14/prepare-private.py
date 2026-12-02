from pathlib import Path
import hashlib, shutil
p=Path('/tmp/witcher-audit/planner-details-v14'); prev=Path('/tmp/witcher-audit/planner-details-v13')
s=(prev/'MapMenu.as').read_text()
old='var scrollable:Boolean = wpInfo.visible && bodyField.textHeight>bodyField.height-4;'
new='var scrollable:Boolean = wpOpen && wpDetails && wpInfo.visible && bodyField.textHeight>bodyField.height-4;'
assert s.count(old)==1
(p/'MapMenu.as').write_text(s.replace(old,new))
t=(prev/'test-projection.py').read_text()
extra=r'''
test('closed and compact views never query native overflow metrics',()=>{
 const originalInfo=wpInfo;
 const hostile={visible:true,tfObjective:{get textHeight(){throw new Error('Premature native textHeight query');},get height(){throw new Error('Premature native height query');}}};
 wpInfo=hostile;wpOpen=false;wpDetails=false;wpLayoutHints(true);assert.equal(wpSelectHint.visible,true);
 wpDetails=true;wpLayoutHints(true);assert.equal(wpSelectHint.visible,false);
 wpOpen=true;wpDetails=false;wpLayoutHints(true);assert.equal(wpSelectHint.visible,true);
 wpDetails=true;wpInfo.visible=false;wpLayoutHints(true);assert.equal(wpSelectHint.visible,false);
 wpInfo=originalInfo;
});
test('open detail overflow measures the native body and controls Scroll visibility',()=>{
 let measurements=0;
 wpOpen=true;wpDetails=true;wpInfo={visible:true,tfObjective:{get textHeight(){measurements++;return 60;},height:80}};
 wpLayoutHints(true);assert.equal(measurements,1);assert.equal(wpSelectHint.visible,false);assert.equal(wpBackHint.visible,true);
 wpInfo.tfObjective.height=40;wpLayoutHints(true);assert.equal(measurements,2);assert.equal(wpSelectHint.visible,true);assert.equal(wpUpHint.visible,true);
});
'''
t=t.replace('if(failures.length){',extra+'if(failures.length){').replace("'of 36'","'of 38'").replace("'36 checks passed'","'38 checks passed'")
(p/'test-projection.py').write_text(t)
(p/'build_private.py').write_text((prev/'build_private.py').read_text().replace('planner-details-v13','planner-details-v14'))
for name in ['MapMenu.as','test-projection.py']:
 print(name,hashlib.sha256((p/name).read_bytes()).hexdigest())
