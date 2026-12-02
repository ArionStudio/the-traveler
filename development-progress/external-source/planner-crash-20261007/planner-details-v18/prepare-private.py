from pathlib import Path
p=Path(__file__).resolve().parent;root=p.parent
s=(root/'planner-details-v17/MapMenu.as').read_text()
s=s.replace('        private var wpPlacementReady:Boolean = false;\n','',1)
block='''            if(!wpPlacementReady)
            {
                trace("[WP17] show frame registration before");
                addEventListener(Event.ENTER_FRAME,wpUpdatePlacement,false,0,true);
                trace("[WP17] show frame registration after");
                wpPlacementReady = true;
            }
'''
assert s.count(block)==1
s=s.replace(block,'',1)
line='            trace("[WP17] init snapshot registration after");'
assert s.count(line)==1
s=s.replace(line,line+'''\n            trace("[WP17] init frame registration before");
            addEventListener(Event.ENTER_FRAME,wpUpdatePlacement,false,0,true);
            trace("[WP17] init frame registration after");''',1)
s=s.replace('[WP17]','[WP18]')
start=s.index('private function wpSetText(');begin=s.index('{',start);end=begin+1;depth=1
while depth:
 depth+=(s[end]=='{')-(s[end]=='}');end+=1
text=s[start:end]
def mark(line,label):
 global text
 assert text.count(line)==1,(label,line)
 indent=line[:len(line)-len(line.lstrip())]
 text=text.replace(line,indent+'trace("[WP18] text '+label+' before");\n'+line+'\n'+indent+'trace("[WP18] text '+label+' after");',1)
for line,label in [
('            row.setData({objectiveName:text,objectiveScriptName:0,highlighted:false,isQuestTracked:false});','setData'),
('            row.validateNow();','validateNow'),
('            var tf:TextField = row["tfObjective"] as TextField;','field getter'),
('            var format:TextFormat = tf.defaultTextFormat;','default format getter'),
('            tf.defaultTextFormat = format;','default format assignment'),
('            tf.htmlText = text;','htmlText'),
('            tf.setTextFormat(format);','setTextFormat'),
('            tf.textColor = color>=0 ? uint(color) : (selected ? 0xF6C34B : (body ? 0xC5C0B5 : 0xEEE9DF));','textColor'),
('            tf.height = Math.min(tf.textHeight+6,heightLimit>0 ? heightLimit : (body ? (wpDetails ? 320 : 132) : 90));','textHeight and height'),
('            row.selected = selected;','selected')]:mark(line,label)
text=text.replace('            var background:MovieClip = row["mcBackground"] as MovieClip;','            trace("[WP18] text background before");\n            var background:MovieClip = row["mcBackground"] as MovieClip;',1)
text=text.replace('            row["mcPinIcon"].visible = false;','            trace("[WP18] text background after");\n            row["mcPinIcon"].visible = false;',1)
s=s[:start]+text+s[end:]
(p/'MapMenu.as').write_text(s)
t=(root/'planner-details-v15/promotion/test-projection.py').read_text()
t=t.replace("source = (Path(__file__).resolve().parent / 'source/PlannerMapSlice.as.inc').read_text()", "source = (Path(__file__).resolve().parent / 'MapMenu.as').read_text()")
t=t.replace("localization = (Path(__file__).resolve().parent / 'source/PlannerMapLocalization.as.inc').read_text()",'localization = source')
t=t.replace('var wpMouseReady=false;', 'function trace(){}\nvar wpTraceFrames=0;\nvar wpMouseReady=false;').replace('newRows=0;newHints=0;wpMouseReady=false;', 'wpTraceFrames=0;newRows=0;newHints=0;wpMouseReady=false;')
(p/'test-projection.py').write_text(t)
(p/'build_private.py').write_text((root/'planner-details-v17/build_private.py').read_text())
print('Private v18 diagnostic-only v15 prepared')
