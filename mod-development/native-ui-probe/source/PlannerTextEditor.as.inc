        // Keyboard editing stays inside Scaleform. Virtual keyboard remains a
        // separate controller path. No game key is rebound outside this modal.
        private var teContext:Object=null;
        private var tePanel:Sprite;
        private var teField:TextField;
        private var teStage:Object;
        private var teFocus:Object;
        private var teResult:Object=null;
        private var teHeld:Object={};
        private var teZone:int=0;
        private var teButtons:Array=[];
        private var teSerial:int=0;
        private var teDelegate:Object;
        private var teChar:uint=0;
        private var teRegistered:Boolean=false;
        private function teOpen(title:String,value:String,maximum:int,multiline:Boolean,format:TextFormat,accept:Function,current:Function,applyLabel:String,cancelLabel:String):Boolean
        {
            if(teContext!=null || stage==null || value.length>maximum || maximum<1 || maximum>2048 || !current() || teSerial==2147483647) return false;
            teDelegate=InputDelegate.getInstance();if(teDelegate.modalInputHandler!=null)return false;
            teSerial++;
            teContext={maximum:maximum,multiline:multiline,accept:accept,current:current,token:teSerial,started:getTimer(),sent:false,ready:false,rejected:0,ignoredHold:false};
            teResult=null;teHeld={};teZone=0;teButtons=[];teStage=stage;teFocus=stage.focus;
            tePanel=new Sprite();tePanel.graphics.beginFill(0,0.35);tePanel.graphics.drawRect(-600,-270,1920,1080);tePanel.graphics.endFill();
            tePanel.graphics.beginFill(0x080706,0.98);tePanel.graphics.drawRect(0,0,720,360);tePanel.graphics.endFill();
            tePanel.graphics.lineStyle(1,0x9c8457);tePanel.graphics.drawRect(0,0,720,360);
            addChild(tePanel);tePanel.x=600;tePanel.y=270;
            var heading:TextField=new TextField();heading.defaultTextFormat=format;heading.text=title;heading.x=24;heading.y=20;heading.width=672;heading.height=45;heading.selectable=false;tePanel.addChild(heading);
            teField=new TextField();teField.defaultTextFormat=format;teField.type="input";teField.selectable=true;teField.restrict=null;teField.maxChars=0;
            teField.multiline=multiline;teField.wordWrap=multiline;teField.background=true;teField.backgroundColor=0x171510;teField.border=true;teField.borderColor=0x9c8457;
            teField.x=24;teField.y=80;teField.width=672;teField.height=multiline?200:48;teField.text=value;tePanel.addChild(teField);
            teField.addEventListener(TextEvent.TEXT_INPUT,teText,false,int.MAX_VALUE,true);
            teButton(applyLabel,24,true,format);teButton(cancelLabel,380,false,format);
            teStage.addEventListener(InputEvent.INPUT,teInput,true,int.MAX_VALUE,true);
            teStage.addEventListener(InputEvent.INPUT,teInput,false,int.MAX_VALUE,true);
            teStage.addEventListener(KeyboardEvent.KEY_DOWN,teKeyboard,true,int.MAX_VALUE,true);
            teStage.addEventListener(KeyboardEvent.KEY_UP,teKeyboard,true,int.MAX_VALUE,true);
            teDelegate.modalInputHandler=teInput;
            teDelegate.addEventListener(InputEvent.INPUT,teInput,false,int.MAX_VALUE,true);
            if(!teRegistered){teRegistered=true;dispatchEvent(new GameEvent(GameEvent.REGISTER,"planner.text.scope",[teScope]));}
            addEventListener(Event.ENTER_FRAME,teFrame,false,int.MAX_VALUE,true);
            addEventListener(Event.REMOVED_FROM_STAGE,teRemoved,false,int.MAX_VALUE,true);
            teStage.focus=teField;teField.setSelection(value.length,value.length);
            trace("TRAVELER_TEXT_UI|stage=open|maximum="+maximum+"|multiline="+multiline+"|length="+teField.length);
            return true;
        }
        private function teButton(label:String,x:Number,accept:Boolean,format:TextFormat):void
        {
            var button:MovieClip=new MovieClip();button.graphics.beginFill(0x342c1b);button.graphics.drawRect(0,0,316,44);button.graphics.endFill();
            button.x=x;button.y=300;button.buttonMode=true;button.mouseChildren=false;button["teAccept"]=accept;
            var text:TextField=new TextField();text.defaultTextFormat=format;text.text=label;text.width=300;text.height=40;text.x=8;text.selectable=false;button.addChild(text);
            button.addEventListener(MouseEvent.CLICK,teClick,false,0,true);tePanel.addChild(button);teButtons.push(button);
        }
        private function teKeyboard(event:KeyboardEvent):void
        {
            if(teContext==null)return;
            event.preventDefault();
            // InputDelegate recorded the opening Enter before this modal
            // existed. Let releases clear its pressed-key state; its modal
            // handler still owns the resulting InputEvent.
            if(event.type==KeyboardEvent.KEY_UP)return;
            event.stopImmediatePropagation();
            teChar=event.charCode;
            teHandle(new InputEvent(InputEvent.INPUT,new InputDetails("key",event.keyCode,event.type==KeyboardEvent.KEY_DOWN?InputValue.KEY_DOWN:InputValue.KEY_UP,null,0,event.ctrlKey,event.altKey,event.shiftKey)));
            teChar=0;
        }
        private function teScope(data:Object):void
        {
            if(teContext==null || data==null || data.token!==teContext.token || typeof data.active!="boolean")return;
            if(data.active)teContext.ready=true;
            else {teClose();trace("TRAVELER_TEXT_UI|stage=scope_rejected");}
        }
        private function teClick(event:MouseEvent):void
        {event.stopImmediatePropagation();teFinish(event.currentTarget["teAccept"]===true);}
        private function teText(event:TextEvent):void
        {
            if(teContext==null || teField==null) return;
            var length:int=teField.length-(teField.selectionEndIndex-teField.selectionBeginIndex)+event.text.length;
            if(length>teContext.maximum || (!teContext.multiline && (event.text.indexOf("\n")>=0 || event.text.indexOf("\r")>=0)))
            {event.preventDefault();teReject("text_input",event.text.length);}
        }
        private function teInput(event:InputEvent):void
        {teHandle(event);}
        private function teHandle(event:InputEvent):Boolean
        {
            if(teContext==null) return false;
            var code:int=event.details.code;var down:Boolean=event.details.value==InputValue.KEY_DOWN;var up:Boolean=event.details.value==InputValue.KEY_UP;
            var key:String="$"+code;
            var hold:Boolean=event.details.value==InputValue.KEY_HOLD;
            var fresh:Boolean=down && teHeld[key]!==true;
            // The key that opened this field can arrive as HOLD without a
            // DOWN owned by the field. In a note it must not insert newlines.
            // Enter inserts once per new press; owned character keys repeat.
            if(teContext.ready && teZone==0 && (down || (hold && teHeld[key]===true)) && (code!=KeyCode.ENTER || fresh))teEditKey(event.details);
            if(hold && teHeld[key]!==true && !teContext.ignoredHold)
            {teContext.ignoredHold=true;trace("TRAVELER_TEXT_UI|stage=inherited_hold_ignored|code="+code);}
            // Opening Enter may still release here. Only a complete new press
            // can accept/cancel. Note Enter remains a newline in the text field.
            if(down)teHeld[key]=true;
            if(up)
            {
                var pressed:Boolean=teHeld[key]===true;delete teHeld[key];
                if(pressed && code==KeyCode.TAB)
                {
                    teZone=(teZone+1)%3;teStage.focus=teZone==0?teField:null;
                    for(var i:int=0;i<teButtons.length;i++)teButtons[i].alpha=teZone==0 || teZone==i+1?1:0.45;
                }
                else if(pressed && (code==KeyCode.ESCAPE || code==KeyCode.PAD_B_CIRCLE))teFinish(false);
                else if(pressed && teContext.ready && (code==KeyCode.PAD_A_CROSS || (code==KeyCode.ENTER && (!teContext.multiline || teZone>0))))teFinish(teZone!=2);
            }
            event.handled=true;event.stopImmediatePropagation();return true;
        }
        private function teInsert(value:String):void
        {
            if(value==null)return;
            var a:int=teField.selectionBeginIndex;var b:int=teField.selectionEndIndex;
            if(teField.length-(b-a)+value.length>teContext.maximum || (!teContext.multiline && (value.indexOf("\n")>=0 || value.indexOf("\r")>=0)))
            {teReject("insert",value.length);return;}
            teField.replaceText(a,b,value);teField.setSelection(a+value.length,a+value.length);
        }
        private function teReject(source:String,incoming:int):void
        {
            if(teContext.rejected<3)
                trace("TRAVELER_TEXT_UI|stage=length_or_line_rejected|source="+source+"|length="+teField.length+"|string_length="+teField.text.length+"|selection_start="+teField.selectionBeginIndex+"|selection_end="+teField.selectionEndIndex+"|incoming="+incoming+"|maximum="+teContext.maximum+"|multiline="+teContext.multiline);
            teContext.rejected++;
        }
        private function teEditKey(details:InputDetails):void
        {
            var code:int=details.code;var a:int=teField.selectionBeginIndex;var b:int=teField.selectionEndIndex;
            var ctrl:Boolean=details.ctrlKey;var alt:Boolean=details.altKey;var shift:Boolean=details.shiftKey;var value:String="";
            if(ctrl && !alt)
            {
                if(code==65)teField.setSelection(0,teField.length);
                else if(code==86)teInsert(Clipboard.generalClipboard.getData(ClipboardFormats.TEXT_FORMAT) as String);
                return;
            }
            if(code==KeyCode.BACKSPACE || code==KeyCode.DELETE)
            {
                if(a==b){if(code==KeyCode.BACKSPACE && a>0){a--;if(a>0 && teField.text.charCodeAt(a)>=56320 && teField.text.charCodeAt(a)<=57343)a--;}
                    else if(code==KeyCode.DELETE && b<teField.length){b++;if(teField.text.charCodeAt(b-1)>=55296 && teField.text.charCodeAt(b-1)<=56319 && b<teField.length)b++;}}
                teField.replaceText(a,b,"");teField.setSelection(a,a);return;
            }
            if(code==KeyCode.LEFT || code==KeyCode.RIGHT || code==KeyCode.HOME || code==KeyCode.END)
            {
                var pos:int=code==KeyCode.HOME?0:code==KeyCode.END?teField.length:code==KeyCode.LEFT?Math.max(0,a-(a==b?1:0)):Math.min(teField.length,b+(a==b?1:0));
                teField.setSelection(pos,pos);return;
            }
            if(code==KeyCode.ENTER){if(teContext.multiline)teInsert("\n");return;}
            if(teChar>=32 && teChar!=127)value=String.fromCharCode(teChar);
            else if(alt)return;
            else if(code>=65 && code<=90)value=String.fromCharCode(shift?code:code+32);
            else if(code>=48 && code<=57)value=shift?")!@#$%^&*(".charAt(code-48):String.fromCharCode(code);
            else if(code>=96 && code<=105)value=String(code-96);
            else if(code==32)value=" ";
            else
            {
                var plain:Object={186:";",187:"=",188:",",189:"-",190:".",191:"/",192:"`",219:"[",220:"\\",221:"]",222:"'"};
                var shifted:Object={186:":",187:"+",188:"<",189:"_",190:">",191:"?",192:"~",219:"{",220:"|",221:"}",222:"\""};
                if(plain[code]!=undefined)value=shift?shifted[code]:plain[code];
            }
            if(value!="")teInsert(value);
        }
        private function teFinish(accept:Boolean):void
        {
            if(teContext==null || teResult!=null) return;
            if(accept && teField.text.length>teContext.maximum){trace("TRAVELER_TEXT_UI|stage=length_rejected");return;}
            teResult={accept:accept,text:teField.text};
        }
        private function teFrame(event:Event):void
        {
            var context:Object=teContext;if(context==null)return;
            var valid:Boolean=context.current();if(teContext!==context)return;
            if(!valid){teClose();trace("TRAVELER_TEXT_UI|stage=context_changed");return;}
            if(!context.sent){context.sent=true;dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerTextScope",[context.token,true]));return;}
            if(!context.ready && getTimer()-context.started>3000){teClose();trace("TRAVELER_TEXT_UI|stage=scope_timeout");return;}
            if(teResult==null)return;
            var result:Object=teResult;teClose();
            trace("TRAVELER_TEXT_UI|stage="+(result.accept?"accepted":"cancelled"));
            if(result.accept && context.current())context.accept(result.text);
        }
        private function teRemoved(event:Event):void
        {if(event.target===this)teClose();}
        private function teClose():void
        {
            var context:Object=teContext;
            teContext=null;teResult=null;teHeld={};
            if(teDelegate!=null)
            {
                if(teDelegate.modalInputHandler==teInput)teDelegate.modalInputHandler=null;
                teDelegate.removeEventListener(InputEvent.INPUT,teInput,false);teDelegate=null;
            }
            if(teStage!=null)
            {
                teStage.removeEventListener(InputEvent.INPUT,teInput,true);teStage.removeEventListener(InputEvent.INPUT,teInput,false);
                teStage.removeEventListener(KeyboardEvent.KEY_DOWN,teKeyboard,true);
                teStage.removeEventListener(KeyboardEvent.KEY_UP,teKeyboard,true);
                if(teStage.focus===teField || (teZone>0 && teStage.focus==null))teStage.focus=teFocus;
            }
            removeEventListener(Event.ENTER_FRAME,teFrame);removeEventListener(Event.REMOVED_FROM_STAGE,teRemoved);
            if(tePanel!=null && tePanel.parent!=null)tePanel.parent.removeChild(tePanel);
            tePanel=null;teField=null;teStage=null;teFocus=null;teButtons=[];
            if(context!=null && context.sent)dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerTextScope",[context.token,false]));
        }
