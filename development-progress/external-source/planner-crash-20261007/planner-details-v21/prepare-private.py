from pathlib import Path
p=Path(__file__).resolve().parent;prev=p.parent/'planner-details-v20'
s=(prev/'MapMenu.as').read_text().replace('[WP20]','[WP21]')
s=s.replace('''        private function wpSetText(row:MovieClip,text:String,selected:Boolean,body:Boolean=false,width:Number=420,fontSize:Number=0,color:int=-1,heightLimit:Number=0):void
        {
''','''        private function wpSetText(row:MovieClip,text:String,selected:Boolean,body:Boolean=false,width:Number=420,fontSize:Number=0,color:int=-1,heightLimit:Number=0):void
        {
            trace("[WP21] text formatter entry");
''',1)
replacements={
'            format.size = fontSize>0 ? fontSize : (body ? 18 : 20);':'''            var resolvedFont:Number = 20;
            if(body) resolvedFont = 18;
            if(fontSize>0) resolvedFont = fontSize;
            format.size = resolvedFont;''',
'            tf.textColor = color>=0 ? uint(color) : (selected ? 0xF6C34B : (body ? 0xC5C0B5 : 0xEEE9DF));':'''            var resolvedColor:uint = uint(0xEEE9DF);
            if(body) resolvedColor = uint(0xC5C0B5);
            if(selected) resolvedColor = uint(0xF6C34B);
            if(color>=0) resolvedColor = uint(color);
            tf.textColor = resolvedColor;''',
'            tf.height = Math.min(tf.textHeight+6,heightLimit>0 ? heightLimit : (body ? (wpDetails ? 320 : 132) : 90));':'''            var heightCap:Number = 90;
            if(body)
            {
                heightCap = 132;
                if(wpDetails) heightCap = 320;
            }
            if(heightLimit>0) heightCap = heightLimit;
            tf.height = Math.min(tf.textHeight+6,heightCap);'''
}
for old,new in replacements.items():
 assert s.count(old)==1
 s=s.replace(old,new,1)
(p/'MapMenu.as').write_text(s)
t=(prev/'test-projection.py').read_text()
extra=r'''
test('formatter typed font fallbacks and overrides match all original values',()=>{
 for(const body of [false,true])for(const fontSize of [0,-1,16,18,22]){
  const target=row();wpFormatTextForTest(target,'Native text',false,body,420,fontSize);assert.equal(target.tfObjective.appliedFormat.size,fontSize>0?fontSize:(body?18:20));
 }
});
test('formatter typed color fallbacks and explicit overrides preserve priority',()=>{
 for(const body of [false,true])for(const selected of [false,true])for(const color of [-1,-2,0,0xF6C34B,0xC5C0B5,0xBDAA82]){
  const target=row();wpFormatTextForTest(target,'Native text',selected,body,420,0,color);assert.equal(target.tfObjective.textColor,color>=0?uint(color):(selected?0xF6C34B:(body?0xC5C0B5:0xEEE9DF)));
 }
});
test('typed heightCap preserves detail list row defaults positive caps and content bounds',()=>{
 for(const details of [false,true])for(const body of [false,true])for(const heightLimit of [0,-1,60,84,108,320])for(const textHeight of [12,2000]){
  wpDetails=details;const target=row();Object.defineProperty(target.tfObjective,'textHeight',{get(){return textHeight;}});
  wpFormatTextForTest(target,'Native text',false,body,420,0,-1,heightLimit);
  const limit=heightLimit>0?heightLimit:(body?(details?320:132):90);assert.equal(target.tfObjective.height,Math.min(textHeight+6,limit));
 }
});
'''
t=t.replace('if(failures.length){',extra+'if(failures.length){').replace("'of 45'","'of 48'").replace("'45 checks passed'","'48 checks passed'")
(p/'test-projection.py').write_text(t)
(p/'build_private.py').write_text((prev/'build_private.py').read_text())
print('Private v21 typed-local formatter repair prepared')
